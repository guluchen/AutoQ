#include "autoq/stemmed.hh"

#include <algorithm>
#include <optional>
#include <unordered_map>
#include <unordered_set>

namespace AUTOQ {

template <typename Symbol>
struct StemmedAutomaton<Symbol>::TailNode {
    using State = typename Quantum::State;
    using Rule = std::pair<typename Quantum::SymbolTag, std::vector<Tail>>;
    using StateIds = std::unordered_map<const TailNode*, State>;

    size_t depth;
    std::vector<Rule> rules;

    State append_to(Quantum& graph, StateIds& ids) const {
        const auto [entry, inserted] = ids.try_emplace(this, graph.stateNum);
        const auto source = entry->second;
        if (inserted) {
            ++graph.stateNum;
            for (const auto& [label, children] : rules) {
                typename Quantum::StateVector targets;
                for (const auto& child : children)
                    targets.push_back(child->append_to(graph, ids));
                graph.transitions[label][source].insert(std::move(targets));
            }
        }
        return source;
    }
};

template <typename Symbol>
struct StemmedAutomaton<Symbol>::TailPool {
    using Rule = typename TailNode::Rule;
    using State = typename Quantum::State;
    using StateRule = std::pair<typename Quantum::SymbolTag, typename Quantum::StateVector>;

    struct Less {
        bool operator()(const Tail& left, const Tail& right) const {
            return std::tie(left->depth, left->rules) < std::tie(right->depth, right->rules);
        }
    };
    std::set<Tail, Less> nodes;
    std::unordered_map<const TailNode*, Tail> imported;

    Tail intern(size_t depth, std::vector<Rule> rules) {
        std::sort(rules.begin(), rules.end());
        return *nodes.insert(std::make_shared<TailNode>(TailNode{depth, std::move(rules)})).first;
    }

    Tail from_graph(const Quantum& graph) {
        if (graph.finalStates.empty())
            return {};
        std::vector<std::vector<StateRule>> outgoing(graph.stateNum);
        for (const auto& [label, sources] : graph.transitions) {
            for (const auto& [source, targets] : sources) {
                for (const auto& children : targets)
                    outgoing.at(source).emplace_back(label, children);
            }
        }
        std::vector<Tail> packed(graph.stateNum);
        const auto visit = [&](auto&& self, State state, size_t depth) -> Tail {
            if (packed.at(state))
                return packed[state];
            std::vector<Rule> rules;
            for (const auto& [label, children] : outgoing.at(state)) {
                std::vector<Tail> targets;
                for (const auto child : children)
                    targets.push_back(self(self, child, depth + 1));
                rules.emplace_back(label, std::move(targets));
            }
            return packed[state] = intern(depth, std::move(rules));
        };
        return visit(visit, graph.finalStates.front(), 0);
    }

    Tail import_tail(const Tail& tail) {
        if (const auto found = imported.find(tail.get()); found != imported.end())
            return found->second;
        std::optional<std::vector<Rule>> rewritten;
        for (size_t i = 0; i < tail->rules.size(); ++i) {
            const auto& children = tail->rules[i].second;
            for (size_t j = 0; j < children.size(); ++j) {
                auto shared = import_tail(children[j]);
                if (shared != children[j]) {
                    if (!rewritten)
                        rewritten = tail->rules;
                    (*rewritten)[i].second[j] = std::move(shared);
                }
            }
        }
        const auto canonical = rewritten ? intern(tail->depth, std::move(*rewritten)) : *nodes.insert(tail).first;
        imported.emplace(tail.get(), canonical);
        return canonical;
    }
};

template <typename Symbol>
StemmedAutomaton<Symbol>::StemmedAutomaton(Quantum graph, size_t classical_bits, int qubits)
    : stem_(classical_bits), qubits_(qubits), vars_(graph.vars), constraints_(graph.constraints) {
    using State = typename Quantum::State;
    using Transition = std::pair<typename Quantum::SymbolTag, typename Quantum::StateVector>;
    std::vector<std::vector<Transition>> outgoing(graph.stateNum);
    for (const auto& [label, sources] : graph.transitions) {
        for (const auto& [source, targets] : sources) {
            for (const auto& children : targets)
                outgoing.at(source).emplace_back(label, children);
        }
    }

    auto frontier = graph.finalStates;
    typename Quantum::StateSet stem_states;
    for (auto& layer : stem_) {
        std::map<State, size_t> child_indices;
        typename Quantum::StateVector children_at_next_layer;
        for (const auto state : frontier) {
            if (!stem_states.insert(state).second)
                THROW_AUTOQ_ERROR("An sLSTA state is used at more than one stem position.");
            auto& edges = layer.emplace_back();
            for (const auto& [label, children] : outgoing.at(state)) {
                if (children.size() != 1 || !label.is_internal()
                    || (label.symbol().qubit() != stem_label(false) && label.symbol().qubit() != stem_label(true)))
                    THROW_AUTOQ_ERROR("Expected one unary Boolean transition per stem position along each path.");
                const auto child = children.front();
                const auto [entry, inserted] = child_indices.try_emplace(child, child_indices.size());
                if (inserted)
                    children_at_next_layer.push_back(child);
                edges.push_back({label.symbol().qubit() == stem_label(true), label.tag(), entry->second});
            }
        }
        frontier = std::move(children_at_next_layer);
    }

    // Quantum gates expect the ordinary fixed-depth, qubit-ordered LSTA shape.
    typename Quantum::StateSet quantum_level(frontier.begin(), frontier.end());
    for (int qubit = 1; qubit <= qubits_ + 1 && !quantum_level.empty(); ++qubit) {
        typename Quantum::StateSet next;
        for (const auto state : quantum_level) {
            if (stem_states.contains(state))
                THROW_AUTOQ_ERROR("An sLSTA state is shared between the stem and the quantum part.");
            for (const auto& [label, children] : outgoing.at(state)) {
                if (qubit <= qubits_) {
                    if (!label.is_internal() || label.symbol().qubit() != qubit || children.size() != 2)
                        THROW_AUTOQ_ERROR("Expected a binary transition for qubit " + std::to_string(qubit) + ".");
                    next.insert(children.begin(), children.end());
                } else if (!label.is_leaf() || !children.empty()) {
                    THROW_AUTOQ_ERROR("Expected an amplitude at the end of the quantum part.");
                }
            }
        }
        quantum_level = std::move(next);
    }

    std::erase_if(graph.transitions, [](const auto& transition) {
        const auto& label = transition.first;
        return label.is_internal() && label.symbol().qubit() < 0;
    });
    graph.qubitNum = qubits_;
    TailPool pool;
    for (const auto root : frontier) {
        auto tail = graph;
        tail.finalStates = {root};
        tail.remove_useless();
        tails_.push_back(pool.from_graph(tail));
    }
    trim();
    reduce_stem();
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::trim() {
    std::vector<bool> live;
    for (const auto& tail : tails_)
        live.push_back(static_cast<bool>(tail));

    // Remove edges with no continuation, then keep only states and tails
    // reachable from the surviving roots. Neither pass changes a color mask.
    for (auto layer = stem_.rbegin(); layer != stem_.rend(); ++layer) {
        std::vector<bool> parents;
        for (auto& edges : *layer) {
            std::erase_if(edges, [&](const Edge& edge) { return edge.colors == 0 || !live[edge.child]; });
            parents.push_back(!edges.empty());
        }
        live = std::move(parents);
    }

    for (size_t depth = 0; depth < stem_.size(); ++depth) {
        auto& layer = stem_[depth];
        const size_t children = depth + 1 < stem_.size() ? stem_[depth + 1].size() : tails_.size();
        std::vector<bool> reachable(children);
        Layer kept;
        for (size_t state = 0; state < layer.size(); ++state) {
            if (!live[state])
                continue;
            for (const auto& edge : layer[state])
                reachable[edge.child] = true;
            kept.push_back(std::move(layer[state]));
        }
        std::vector<size_t> new_ids(children);
        size_t new_id = 0;
        for (size_t child = 0; child < children; ++child) {
            if (reachable[child])
                new_ids[child] = new_id++;
        }
        for (auto& edges : kept) {
            for (auto& edge : edges)
                edge.child = new_ids[edge.child];
        }
        layer = std::move(kept);
        live = std::move(reachable);
    }
    std::vector<Tail> kept;
    for (size_t tail = 0; tail < tails_.size(); ++tail) {
        if (live[tail])
            kept.push_back(std::move(tails_[tail]));
    }
    tails_ = std::move(kept);
}

template <typename Symbol>
size_t StemmedAutomaton<Symbol>::stem_state_count() const {
    size_t count = 0;
    for (const auto& layer : stem_)
        count += layer.size();
    return count;
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::reduce_stem() {
    std::vector<size_t> child_ids;
    std::unordered_map<const TailNode*, size_t> tail_ids;
    std::vector<Tail> distinct_tails;
    for (auto& tail : tails_) {
        const auto [id, inserted] = tail_ids.try_emplace(tail.get(), distinct_tails.size());
        child_ids.push_back(id->second);
        if (inserted)
            distinct_tails.push_back(std::move(tail));
    }
    tails_ = std::move(distinct_tails);

    // Compare exact Boolean labels, masks and canonical children at each depth.
    for (auto layer = stem_.rbegin(); layer != stem_.rend(); ++layer) {
        std::map<std::vector<Edge>, size_t> ids;
        std::vector<size_t> parent_ids;
        for (auto& edges : *layer) {
            for (auto& edge : edges)
                edge.child = child_ids[edge.child];
            std::sort(edges.begin(), edges.end());
            edges.erase(std::unique(edges.begin(), edges.end()), edges.end());
            parent_ids.push_back(ids.try_emplace(std::move(edges), ids.size()).first->second);
        }
        Layer reduced(ids.size());
        while (!ids.empty()) {
            auto entry = ids.extract(ids.begin());
            reduced[entry.mapped()] = std::move(entry.key());
        }
        *layer = std::move(reduced);
        child_ids = std::move(parent_ids);
    }
}

template <typename Symbol>
StemmedAutomaton<Symbol> StemmedAutomaton<Symbol>::restrict_bit(size_t bit, bool value) const {
    auto result = *this;
    for (auto& edges : result.stem_.at(bit))
        std::erase_if(edges, [&](const Edge& edge) { return edge.value != value; });
    result.trim();
    return result;
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::set_bit(size_t bit, bool value) {
    for (auto& edges : stem_.at(bit)) {
        for (auto& edge : edges)
            edge.value = value;
    }
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::not_bit(size_t bit) {
    for (auto& edges : stem_.at(bit)) {
        for (auto& edge : edges)
            edge.value = !edge.value;
    }
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::apply_downward(StemmedBinary operation, const std::vector<size_t>& sources,
                                             size_t destination) {
    if (sources.empty() || (operation != StemmedBinary::Xor && sources.size() != 1))
        THROW_AUTOQ_ERROR("Invalid source count for a downward classical operation.");
    if (destination >= stem_.size() || std::any_of(sources.begin(), sources.end(),
        [&](size_t source) { return source >= destination; }))
        THROW_AUTOQ_ERROR("Each source bit must precede the destination in stem order.");

    const size_t first = *std::min_element(sources.begin(), sources.end());
    std::vector<bool> read(destination, false);
    for (const auto source : sources)
        read[source] = !read[source]; // Repeated XOR operands cancel in pairs.
    const auto write = [operation, overwrite = sources.size() > 1](bool carried, bool old) {
        switch (operation) {
            case StemmedBinary::Copy: return carried;
            case StemmedBinary::And: return carried && old;
            case StemmedBinary::Or: return carried || old;
            case StemmedBinary::Xor: return carried != (!overwrite && old);
        }
        THROW_AUTOQ_ERROR("Unknown downward classical operation.");
    };

    const auto original_stem_size = stem_state_count();
    // State copies carry the parity of the source bits read so far. For a
    // binary instruction this is just the value of its one source bit.
    for (auto& edges : stem_[first]) {
        for (auto& edge : edges)
            edge.child = 2 * edge.child + (read[first] && edge.value);
    }
    for (size_t depth = first + 1; depth <= destination; ++depth) {
        auto& layer = stem_[depth];
        Layer expanded;
        expanded.reserve(2 * layer.size());
        for (const auto& edges : layer) {
            for (const bool carried : {false, true}) {
                for (auto& edge : expanded.emplace_back(edges)) {
                    if (depth == destination)
                        edge.value = write(carried, edge.value);
                    else
                        edge.child = 2 * edge.child + (carried != (read[depth] && edge.value));
                }
            }
        }
        layer = std::move(expanded);
    }
    trim();
    // Each reachable stem state retains its rules in at least one copy, so a
    // growing number of rules here also implies a growing number of states.
    if (stem_state_count() > original_stem_size)
        reduce_stem();
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::xor_downward(size_t source, size_t destination) {
    apply_downward(StemmedBinary::Xor, {source}, destination);
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::forget() {
    // Each tail already has a path through nonempty stem masks. Removing
    // the stem makes those tails roots and drops only the stem color prefix.
    stem_.clear();
    reduce_stem();
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::join(StemmedAutomaton other) {
    if (qubits_ != other.qubits_ || stem_.size() != other.stem_.size()
        || vars_ != other.vars_ || constraints_ != other.constraints_)
        THROW_AUTOQ_ERROR("sLSTA branches must have the same shape and symbolic constraints.");
    for (size_t depth = 0; depth < stem_.size(); ++depth) {
        const auto offset = depth + 1 < stem_.size() ? stem_[depth + 1].size() : tails_.size();
        for (auto& edges : other.stem_[depth]) {
            for (auto& edge : edges)
                edge.child += offset;
            stem_[depth].push_back(std::move(edges));
        }
    }
    for (auto& tail : other.tails_)
        tails_.push_back(std::move(tail));
    TailPool pool;
    for (auto& tail : tails_)
        tail = pool.import_tail(tail);
    reduce_stem();
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::measure_into(size_t bit, int qubit) {
    auto outcome_one = *this;
    const auto write_outcome = [&](StemmedAutomaton& branch, bool outcome) {
        branch.set_bit(bit, outcome);
        branch.apply_quantum([&](Quantum& tail) { tail = tail.measure(qubit, outcome); });
    };
    write_outcome(*this, false);
    write_outcome(outcome_one, true);
    join(std::move(outcome_one));
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::apply_quantum(const std::function<void(Quantum&)>& operation) {
    TailPool pool;
    std::unordered_map<const TailNode*, Tail> transformed;
    // Hold the previous roots while the transformation cache uses their addresses.
    auto old_tails = std::move(tails_);
    tails_.reserve(old_tails.size());
    for (const auto& tail : old_tails) {
        const auto [entry, inserted] = transformed.try_emplace(tail.get());
        if (inserted) {
            auto graph = empty_quantum_graph();
            typename TailNode::StateIds ids;
            graph.finalStates = {tail->append_to(graph, ids)};
            operation(graph);
            if (graph.finalStates.size() > 1)
                THROW_AUTOQ_ERROR("A quantum operation must preserve a single root per sLSTA tail.");
            entry->second = pool.from_graph(graph);
        }
        tails_.push_back(entry->second);
    }
    // Some AutoQ gates also remove unproductive transitions.
    if (std::any_of(tails_.begin(), tails_.end(), [](const Tail& tail) { return !tail; }))
        trim();
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::apply_gate(const std::string& gate, const QasmRegexes& regexes,
                                         const std::vector<int>& qubit_permutation) {
    const auto execute_gate = [&](Quantum& tail) { tail.single_gate_execute(gate, regexes, qubit_permutation); };
    if (tails_.empty()) {
        // Check gate syntax even when a branch has no configurations.
        auto dummy = Quantum::zero_amplitude(qubits_);
        execute_gate(dummy);
    } else {
        apply_quantum(execute_gate);
    }
}

template <typename Symbol>
typename StemmedAutomaton<Symbol>::Quantum StemmedAutomaton<Symbol>::empty_quantum_graph() const {
    Quantum graph;
    graph.qubitNum = qubits_;
    graph.vars = vars_;
    graph.constraints = constraints_;
    return graph;
}

template <typename Symbol>
typename StemmedAutomaton<Symbol>::Quantum StemmedAutomaton<Symbol>::to_automaton() const {
    auto graph = empty_quantum_graph();
    std::vector<typename Quantum::State> layer_offsets;
    for (const auto& layer : stem_) {
        layer_offsets.push_back(graph.stateNum);
        graph.stateNum += layer.size();
    }
    typename Quantum::StateVector tail_roots;
    typename TailNode::StateIds tail_ids;
    for (const auto& tail : tails_)
        tail_roots.push_back(tail->append_to(graph, tail_ids));
    if (stem_.empty()) {
        std::sort(tail_roots.begin(), tail_roots.end());
        tail_roots.erase(std::unique(tail_roots.begin(), tail_roots.end()), tail_roots.end());
        graph.finalStates = std::move(tail_roots);
        return graph;
    }
    for (size_t depth = 0; depth < stem_.size(); ++depth) {
        for (size_t state = 0; state < stem_[depth].size(); ++state) {
            const auto source = layer_offsets[depth] + static_cast<typename Quantum::State>(state);
            if (depth == 0)
                graph.finalStates.push_back(source);
            for (const auto& edge : stem_[depth][state]) {
                const auto child = depth + 1 < stem_.size()
                    ? layer_offsets[depth + 1] + static_cast<typename Quantum::State>(edge.child)
                    : tail_roots[edge.child];
                graph.transitions[{Symbol(stem_label(edge.value)), edge.colors}][source]
                    .insert(typename Quantum::StateVector{child});
            }
        }
    }
    return graph;
}

template <typename Symbol>
StemmedSize StemmedAutomaton<Symbol>::size() const {
    StemmedSize result;
    for (const auto& layer : stem_) {
        result.states += layer.size();
        for (const auto& edges : layer)
            result.transitions += edges.size();
    }
    std::unordered_set<const TailNode*> seen;
    const auto count = [&](auto&& self, const Tail& node) -> void {
        if (!seen.insert(node.get()).second)
            return;
        ++result.states;
        result.transitions += node->rules.size();
        for (const auto& rule : node->rules) {
            for (const auto& child : rule.second)
                self(self, child);
        }
    };
    for (const auto& tail : tails_)
        count(count, tail);
    return result;
}

template <typename Symbol>
bool StemmedAutomaton<Symbol>::included_in(const StemmedAutomaton& post, const StemmedSizeReporter& report,
                                           InclusionMode mode) const {
    if (qubits_ != post.qubits_ || stem_.size() != post.stem_.size())
        THROW_AUTOQ_ERROR("sLSTA inclusion requires the same classical and quantum dimensions.");
    auto graph = to_automaton();
    // After forget, all tails form one quantum forest. Reduce across roots so
    // copies of the same colored suffix use the same states in the search.
    if (stem_.empty() && graph.finalStates.size() > 1)
        graph.bottom_up_reduce();
    if (report)
        report("before_inclusion", {static_cast<size_t>(graph.stateNum), static_cast<size_t>(graph.count_transitions())});
    if (mode == InclusionMode::IndependentColors)
        THROW_AUTOQ_ERROR("sLSTA inclusion requires a same-color mode.");
    return graph.scaled_inclusion(post.to_automaton(), mode);
}

template class StemmedAutomaton<Symbol::Concrete>;
template class StemmedAutomaton<Symbol::Symbolic>;

} // namespace AUTOQ
