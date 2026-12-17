#include "autoq/stemmed.hh"

#include <algorithm>

namespace AUTOQ {
namespace {

// Append a graph without reduction or recoloring. Return the state ID offset.
template <typename Symbol>
typename Automata<Symbol>::State append_graph(Automata<Symbol>& into, const Automata<Symbol>& from) {
    const auto offset = into.stateNum;
    for (const auto& [label, sources] : from.transitions) {
        for (const auto& [source, targets] : sources) {
            auto& destination = into.transitions[label][source + offset];
            for (auto children : targets) {
                for (auto& child : children)
                    child += offset;
                destination.insert(std::move(children));
            }
        }
    }
    into.stateNum += from.stateNum;
    return offset;
}

} // namespace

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
    for (const auto root : frontier) {
        auto tail = graph;
        tail.finalStates = {root};
        tail.remove_useless();
        tails_.push_back(std::move(tail));
    }
    trim();
}

template <typename Symbol>
void StemmedAutomaton<Symbol>::trim() {
    std::vector<bool> live;
    for (const auto& tail : tails_)
        live.push_back(!tail.finalStates.empty());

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
    std::vector<Quantum> kept;
    for (size_t tail = 0; tail < tails_.size(); ++tail) {
        if (live[tail])
            kept.push_back(std::move(tails_[tail]));
    }
    tails_ = std::move(kept);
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
    for (auto& tail : tails_) {
        operation(tail);
        if (tail.finalStates.size() > 1)
            THROW_AUTOQ_ERROR("A quantum operation must preserve a single root per sLSTA tail.");
    }
    // Some AutoQ gates also remove unproductive transitions.
    if (std::any_of(tails_.begin(), tails_.end(), [](const Quantum& tail) { return tail.finalStates.empty(); }))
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
typename StemmedAutomaton<Symbol>::Quantum StemmedAutomaton<Symbol>::inclusion_graph() const {
    Quantum graph;
    graph.qubitNum = qubits_;
    graph.vars = vars_;
    graph.constraints = constraints_;
    std::vector<typename Quantum::State> layer_offsets;
    for (const auto& layer : stem_) {
        layer_offsets.push_back(graph.stateNum);
        graph.stateNum += layer.size();
    }
    typename Quantum::StateVector tail_roots;
    for (const auto& tail : tails_) {
        const auto offset = append_graph(graph, tail);
        tail_roots.push_back(offset + tail.finalStates.front());
    }
    if (stem_.empty()) {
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
    // The inclusion graph assigns each stem state and each tail a disjoint
    // range of state IDs, so these counts also describe that graph.
    for (const auto& layer : stem_) {
        result.states += layer.size();
        for (const auto& edges : layer)
            result.transitions += edges.size();
    }
    for (const auto& tail : tails_) {
        result.states += tail.stateNum;
        result.transitions += tail.count_transitions();
    }
    return result;
}

template <typename Symbol>
bool StemmedAutomaton<Symbol>::included_in(const StemmedAutomaton& post) const {
    if (qubits_ != post.qubits_ || stem_.size() != post.stem_.size())
        THROW_AUTOQ_ERROR("sLSTA inclusion requires the same classical and quantum dimensions.");
    return inclusion_graph().scaled_inclusion(post.inclusion_graph(), InclusionMode::SameColorSequence);
}

template class StemmedAutomaton<Symbol::Concrete>;
template class StemmedAutomaton<Symbol::Symbolic>;

} // namespace AUTOQ
