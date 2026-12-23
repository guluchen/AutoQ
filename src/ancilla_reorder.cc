#include "autoq/ancilla_reorder.hh"
#include "autoq/symbol/concrete.hh"

#include <algorithm>
#include <array>
#include <fstream>
#include <numeric>
#include <optional>
#include <unordered_map>

namespace AUTOQ {
namespace {

using Automaton = ConcreteAutomata;
using State = Automaton::State;
using Tag = Automaton::Tag;
// Index by the subset of children with a nonzero or wildcard continuation.
using Routes = std::array<Tag, 4>;
using Layout = std::vector<Routes>;
constexpr int left = 1;
constexpr int right = 2;
constexpr int both = left | right;

Tag palette(const Routes& routes) {
    return routes[left] | routes[right] | routes[both];
}

std::optional<Layout> read_layout(const Automaton& aut, bool postcondition) {
    if (aut.hasLoop || aut.qubitNum <= 0 || aut.finalStates.size() != 1
        || (!aut.constraints.empty() && aut.constraints != "true") || !aut.vars.empty())
        return std::nullopt;

    const int width = aut.qubitNum;
    struct Signature {
        int level;
        Routes routes{};
    };
    std::unordered_map<State, Signature> states;
    Layout layout(width + 1);
    for (auto begin = aut.transitions.rbegin(); begin != aut.transitions.rend();) {
        const auto& symbol = begin->first.symbol();
        if (symbol.is_internal() && (symbol.qubit() < 1 || symbol.qubit() > width))
            return std::nullopt;
        const int level = symbol.is_internal() ? symbol.qubit().convert_to<int>() - 1 : width;
        std::vector<State> layer;
        auto rule = begin;
        for (; rule != aut.transitions.rend(); ++rule) {
            const auto& [label, parents] = *rule;
            const auto& symbol = label.symbol();
            if ((level == width && symbol.is_internal())
                || (level != width && (!symbol.is_internal() || symbol.qubit() != level + 1)))
                break;
            if (!label.tag())
                return std::nullopt;
            for (const auto& [parent, tuples] : parents) {
                if (tuples.size() != 1 || tuples.begin()->size() != (level == width ? 0u : 2u))
                    return std::nullopt;
                auto [entry, inserted] = states.try_emplace(parent, Signature{level});
                auto& sig = entry->second;
                if (inserted)
                    layer.push_back(parent);
                if (sig.level != level || ((sig.routes[0] | palette(sig.routes)) & label.tag()))
                    return std::nullopt;
                int route = 0;
                if (level == width) {
                    if (postcondition ? symbol.is_wildcard()
                                      : symbol.valueEqual(Symbol::Concrete(Complex::Complex(1)))) {
                        route = both;
                    } else if (symbol.is_wildcard() || !symbol.complex.isZero()) {
                        return std::nullopt;
                    }
                } else {
                    const auto& children = *tuples.begin();
                    for (int branch = 0; branch < 2; ++branch) {
                        const auto child = states.find(children[branch]);
                        if (child == states.end() || child->second.level != level + 1)
                            return std::nullopt;
                        if (palette(child->second.routes))
                            route |= 1 << branch;
                    }
                }
                sig.routes[route] |= label.tag();
            }
        }

        auto& active = layout[level];
        for (State state : layer) {
            const auto& routes = states.at(state).routes;
            if (!palette(routes))
                continue;
            if (routes[0] || (level != width && !postcondition && routes[both]))
                return std::nullopt;
            if (palette(active) && active != routes)
                return std::nullopt;
            active = routes;
        }
        // A live branch visits every level, so zero states must permit all
        // live colors there. Extra colors on zero states cannot add words.
        if (!palette(active))
            return std::nullopt;
        for (State state : layer) {
            const auto& routes = states.at(state).routes;
            if (routes[0] && (routes[0] & palette(active)) != palette(active))
                return std::nullopt;
        }
        begin = rule;
    }
    const auto root = states.find(aut.finalStates.front());
    if (root == states.end() || root->second.level != 0 || !palette(root->second.routes)
        || std::any_of(layout.begin(), layout.end(), [](const Routes& routes) { return !palette(routes); }))
        return std::nullopt;
    return layout;
}

Automaton make_specification(const Layout& layout, const std::vector<int>& new_to_old,
                             bool postcondition) {
    Automaton result;
    result.qubitNum = static_cast<int>(new_to_old.size());
    result.stateNum = result.qubitNum + 1;
    result.finalStates = {0};
    State zero = -1;
    for (int level = 0; level < result.qubitNum; ++level) {
        const auto& routes = layout[new_to_old[level]];
        const auto symbol = Symbol::Concrete(level + 1);
        const State next = level + 1;
        const State next_zero = zero >= 0 || routes[left] || routes[right] ? result.stateNum++ : -1;
        for (int route : {left, right, both}) {
            if (routes[route])
                result.transitions[{symbol, routes[route]}][level].insert(
                    {route & left ? next : next_zero, route & right ? next : next_zero});
        }
        if (zero >= 0)
            result.transitions[{symbol, palette(routes)}][zero].insert({next_zero, next_zero});
        zero = next_zero;
    }
    const Tag color = palette(layout.back());
    const auto leaf = postcondition ? Symbol::Concrete(Symbol::WildcardAmplitude{})
                                    : Symbol::Concrete(Complex::Complex(1));
    result.transitions[{leaf, color}][result.qubitNum].insert(Automaton::StateVector{});
    if (zero >= 0)
        result.transitions[{Symbol::Concrete{}, color}][zero].insert(Automaton::StateVector{});
    return result;
}

std::vector<int> cuthill_mckee(const std::vector<std::vector<int>>& gates,
                              const std::vector<bool>& pinned) {
    std::vector<std::vector<int>> neighbors(pinned.size());
    for (const auto& gate : gates)
        for (int a : gate)
            for (int b : gate)
                if (a != b && !pinned[a] && !pinned[b])
                    neighbors[a].push_back(b);
    for (auto& list : neighbors) {
        std::sort(list.begin(), list.end());
        list.erase(std::unique(list.begin(), list.end()), list.end());
    }
    auto by_degree = [&](int a, int b) {
        return std::pair(neighbors[a].size(), a) < std::pair(neighbors[b].size(), b);
    };
    for (auto& list : neighbors)
        std::sort(list.begin(), list.end(), by_degree);
    std::vector<int> seeds(pinned.size());
    std::iota(seeds.begin(), seeds.end(), 0);
    std::sort(seeds.begin(), seeds.end(), by_degree);
    auto seen = pinned;
    std::vector<int> order;
    for (int seed : seeds) {
        if (seen[seed])
            continue;
        auto next = order.size();
        order.push_back(seed);
        seen[seed] = true;
        for (; next < order.size(); ++next) {
            for (int neighbor : neighbors[order[next]]) {
                if (!seen[neighbor]) {
                    seen[neighbor] = true;
                    order.push_back(neighbor);
                }
            }
        }
    }
    return order;
}

std::vector<int> inverse(const std::vector<int>& order) {
    std::vector<int> result(order.size());
    for (std::size_t i = 0; i < order.size(); ++i)
        result[order[i]] = static_cast<int>(i);
    return result;
}

std::pair<std::uint64_t, int> score(const std::vector<std::vector<int>>& gates,
                                     const std::vector<int>& old_to_new) {
    std::uint64_t sum = 0;
    int widest = 0;
    for (const auto& gate : gates) {
        const auto [lo, hi] = std::minmax_element(gate.begin(), gate.end(), [&](int a, int b) {
            return old_to_new[a] < old_to_new[b];
        });
        const auto span = old_to_new[*hi] - old_to_new[*lo];
        sum += span;
        widest = std::max(widest, span);
    }
    return {sum, widest};
}

void consider_orders(const std::vector<std::vector<int>>& gates, const std::vector<bool>& pinned,
                     std::vector<int>& best, std::pair<std::uint64_t, int>& best_score) {
    auto movable = cuthill_mckee(gates, pinned);
    for (bool reverse : {false, true}) {
        if (reverse) std::reverse(movable.begin(), movable.end());
        std::vector<int> candidate(pinned.size());
        std::iota(candidate.begin(), candidate.end(), 0);
        auto next = movable.begin();
        for (std::size_t level = 0; level < pinned.size(); ++level)
            if (!pinned[level]) candidate[level] = *next++;
        const auto candidate_score = score(gates, inverse(candidate));
        if (candidate_score < best_score) {
            best_score = candidate_score;
            best = std::move(candidate);
        }
    }
}

} // namespace

std::pair<ConcreteAutomata, ConcreteAutomata> make_ancilla_specifications(
    const std::vector<bool>& fixed_zero, const std::vector<bool>& preserve_basis) {
    const int width = static_cast<int>(fixed_zero.size());
    if (!preserve_basis.empty() && preserve_basis.size() != fixed_zero.size())
        THROW_AUTOQ_ERROR("The ancilla basis mask needs one entry per qubit level.");
    Layout pre(width + 1), post(width + 1);
    for (int level = 0; level < width; ++level) {
        pre[level][left] = 1;
        if (fixed_zero[level]) {
            post[level][left] = 1;
        } else {
            pre[level][right] = 2;
            if (!preserve_basis.empty() && preserve_basis[level]) {
                post[level][left] = 1;
                post[level][right] = 2;
            } else {
                post[level][both] = 3;
            }
        }
    }
    pre.back()[both] = post.back()[both] = 1;
    std::vector<int> identity(width);
    std::iota(identity.begin(), identity.end(), 0);
    return {make_specification(pre, identity, false), make_specification(post, identity, true)};
}

std::pair<ConcreteAutomata, ConcreteAutomata> make_selector_ancilla_specifications(
    const std::vector<bool>& fixed_zero, const std::vector<bool>& preserve_basis) {
    if (fixed_zero.size() < 2 || preserve_basis.size() != fixed_zero.size())
        THROW_AUTOQ_ERROR("The selector obligation requires one selector and matching qubit masks.");

    // Both branches have the same data and clean-wire constraints. The Z
    // branch preserves the selected computational-basis bits; the X branch
    // starts and ends with those bits zero, around controlled Hadamards.
    std::vector<bool> branch_fixed(fixed_zero.begin() + 1, fixed_zero.end());
    const std::vector<bool> branch_preserve(preserve_basis.begin() + 1, preserve_basis.end());
    auto [z_pre, z_post] = make_ancilla_specifications(branch_fixed, branch_preserve);
    for (std::size_t i = 0; i < branch_fixed.size(); ++i)
        branch_fixed[i] = branch_fixed[i] || branch_preserve[i];
    auto [x_pre, x_post] = make_ancilla_specifications(branch_fixed);

    auto combine = [](const Automaton& z, const Automaton& x) {
        Automaton result;
        result.qubitNum = z.qubitNum + 1;
        result.finalStates = {0};
        // The inactive selector branch is identically zero. It accepts both
        // input colors at each remaining level, including the leaf color.
        const State zero_root = 1;
        result.stateNum = result.qubitNum + 1;
        for (int level = 2; level <= result.qubitNum; ++level) {
            const State state = level - 1;
            result.transitions[{Symbol::Concrete(level), 3}][state].insert({state + 1, state + 1});
        }
        result.transitions[{Symbol::Concrete{}, 3}][result.qubitNum].insert(Automaton::StateVector{});

        auto append_branch = [&](const Automaton& branch) {
            const State offset = result.stateNum;
            result.stateNum += branch.stateNum;
            for (const auto& [label, parents] : branch.transitions) {
                const auto& symbol = label.symbol();
                const auto shifted = symbol.is_internal()
                    ? Symbol::Concrete(symbol.qubit().convert_to<int>() + 1) : symbol;
                auto& target = result.transitions[{shifted, label.tag()}];
                for (const auto& [parent, tuples] : parents) {
                    for (auto children : tuples) {
                        for (auto& child : children)
                            child += offset;
                        target[parent + offset].insert(std::move(children));
                    }
                }
            }
            return branch.finalStates.front() + offset;
        };
        const auto z_root = append_branch(z);
        const auto x_root = append_branch(x);
        result.transitions[{Symbol::Concrete(1), 1}][0].insert({z_root, zero_root});
        result.transitions[{Symbol::Concrete(1), 2}][0].insert({zero_root, x_root});
        return result;
    };
    return {combine(z_pre, x_pre), combine(z_post, x_post)};
}

ConcreteAutomata prohibit_joint_one(int width, int first, int second) {
    assert(0 <= first && first < second && second < width);
    Automaton result;
    result.qubitNum = width;
    result.stateNum = 3 * (static_cast<State>(width) + 1);
    result.finalStates = {2};
    constexpr Tag colors = 3;
    for (State level = 0; level < width; ++level) {
        const State any = 3 * level;
        const State zero = any + 1;
        const State pending = any + 2;
        auto& rules = result.transitions[{Symbol::Concrete(level + 1), colors}];
        rules[any].insert({any + 3, any + 3});
        rules[zero].insert({zero + 3, zero + 3});
        if (level == first)
            rules[pending].insert({any + 3, pending + 3});
        else if (level == second)
            rules[pending].insert({any + 3, zero + 3});
        else
            rules[pending].insert({pending + 3, pending + 3});
    }
    const State leaf = 3 * static_cast<State>(width);
    auto& wildcards = result.transitions[{Symbol::Concrete(Symbol::WildcardAmplitude{}), colors}];
    wildcards[leaf].insert(Automaton::StateVector{});
    wildcards[leaf + 2].insert(Automaton::StateVector{});
    result.transitions[{Symbol::Concrete{}, colors}][leaf + 1].insert(Automaton::StateVector{});
    return result;
}

std::optional<std::pair<std::uint64_t, std::uint64_t>> reorder_ancilla_check(
    const std::string& circuit, ConcreteAutomata& pre, ConcreteAutomata& post,
    std::vector<int>& wire_to_level, bool required) {
    std::ifstream input(circuit);
    if (!input)
        THROW_AUTOQ_ERROR("Unable to open file \"" + circuit + "\".");
    return reorder_ancilla_check(input, pre, post, wire_to_level, required);
}

std::optional<std::pair<std::uint64_t, std::uint64_t>> reorder_ancilla_check(
    std::istream& circuit, ConcreteAutomata& pre, ConcreteAutomata& post,
    std::vector<int>& wire_to_level, bool required, const std::vector<bool>& pinned_levels) {
    const auto pre_layout = read_layout(pre, false);
    const int width = pre.qubitNum;
    if (!pinned_levels.empty() && pinned_levels.size() != static_cast<std::size_t>(width))
        THROW_AUTOQ_ERROR("The ancilla ordering needs one pin flag per qubit level.");
    const auto post_layout = pre_layout && width == post.qubitNum
        ? read_layout(post, true) : std::nullopt;
    if (!post_layout) {
        if (required)
            THROW_AUTOQ_ERROR("--reorder requires a product of computational-basis inputs "
                              "and a product wildcard postcondition, "
                              "with independent colors at each level.");
        return std::nullopt;
    }
    std::vector<int> identity(width);
    std::iota(identity.begin(), identity.end(), 0);
    const auto& initial_order = wire_to_level.empty() ? identity : wire_to_level;
    if (!std::is_permutation(initial_order.begin(), initial_order.end(), identity.begin(), identity.end())) {
        if (required)
            THROW_AUTOQ_ERROR("The circuit-to-specification qubit mapping is not a permutation.");
        return std::nullopt;
    }
    const auto gates = read_straight_line_interactions(circuit, initial_order);
    if (!gates) {
        if (required)
            THROW_AUTOQ_ERROR("--reorder requires straight-line unitary QASM.");
        return std::nullopt;
    }
    const auto original = score(*gates, identity);
    auto best_score = original;
    auto best = identity;
    // Try keeping wires fixed by both specs in place as well as moving them.
    // The direct shift additionally fixes the selector and dirty levels.
    const auto required_pins = pinned_levels.empty() ? std::vector<bool>(width) : pinned_levels;
    auto fixed = required_pins;
    for (int level = 0; level < width; ++level)
        fixed[level] = fixed[level] || ((!(*pre_layout)[level][left] || !(*pre_layout)[level][right])
            && !(*post_layout)[level][both]);
    for (const auto& pinned : {required_pins, fixed})
        consider_orders(*gates, pinned, best, best_score);
    if (best != identity) {
        const auto old_to_new = inverse(best);
        if (wire_to_level.empty())
            wire_to_level = identity;
        for (auto& level : wire_to_level)
            level = old_to_new[level];
        pre = make_specification(*pre_layout, best, false);
        post = make_specification(*post_layout, best, true);
    }
    return std::pair{original.first, best_score.first};
}

void for_each_2m_order(std::istream& circuit, const std::vector<bool>& clean,
                       const std::vector<int>& dirty, bool no_reorder,
                       const std::function<void(std::size_t, const std::vector<int>&)>& visit) {
    std::vector<int> identity(clean.size());
    std::iota(identity.begin(), identity.end(), 0);
    const auto gates = no_reorder ? std::nullopt : read_straight_line_interactions(circuit, identity);
    auto base = identity;
    auto base_score = gates ? score(*gates, identity) : std::pair<std::uint64_t, int>{};
    if (gates) consider_orders(*gates, std::vector<bool>(clean.size()), base, base_score);
    auto fixed = clean;
    for (std::size_t i = 0; i < dirty.size(); ++i) {
        auto best = base;
        auto best_score = base_score;
        fixed[dirty[i]] = true;
        if (gates) consider_orders(*gates, fixed, best, best_score);
        fixed[dirty[i]] = false;
        visit(i, best == identity ? std::vector<int>{} : inverse(best));
    }
}

} // namespace AUTOQ
