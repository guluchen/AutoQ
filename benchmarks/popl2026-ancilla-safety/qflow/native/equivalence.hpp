#pragma once

#include "swta.hpp"

#include <algorithm>
#include <deque>
#include <map>
#include <optional>
#include <set>
#include <utility>
#include <vector>

namespace equivalence {

using Coefficient = Algebraic_Complex_Number;
using Support = std::vector<State>;
using Vector = std::vector<Coefficient>;
using Basis = std::map<State, Vector>;

Support successor(const SWTA& automaton, const Support& support, Internal_Symbol symbol, Color color) {
    if (support.empty()) return {};
    std::set<State> next;
    for (State q : support) {
        const auto& t = automaton.transitions[q][symbol][color];
        if (!t.is_present()) return {};
        for (const auto* form : {&t.left, &t.right}) {
            for (const auto& term : form->components) next.insert(term.state);
        }
    }
    return Support(next.begin(), next.end());
}

bool accepts(const SWTA& automaton, const Support& support) {
    return !support.empty() && std::all_of(support.begin(), support.end(), [&](State q) {
        return automaton.states_with_leaf_transitions.get_bit_value(q);
    });
}

struct Edge {
    size_t target;
    Internal_Symbol symbol;
    Color color;
};

struct DomainNode {
    bool accepting = false;
    bool live = false;
    std::vector<Edge> edges;
    std::vector<size_t> predecessors;
};

// Determinize the universal obligations of each SWTA in lockstep.
std::optional<std::vector<DomainNode>> compare_domains(const SWTA& a, const SWTA& b) {
    using Product = std::pair<Support, Support>;
    std::vector<Product> labels{{a.initial_states, b.initial_states}};
    std::map<Product, size_t> index{{labels.front(), 0}};
    std::vector<DomainNode> graph(1);
    std::deque<size_t> accepting;
    for (size_t q = 0; q < labels.size(); ++q) {
        auto [left, right] = labels[q];
        bool left_accepts = accepts(a, left);
        if (left_accepts != accepts(b, right)) return std::nullopt;
        if (left_accepts) {
            graph[q].accepting = true;
            graph[q].live = true;
            accepting.push_back(q);
        }
        for (Internal_Symbol s = 0; s < a.number_of_internal_symbols(); ++s) {
            for (Color c = 0; c < a.number_of_colors(); ++c) {
                Product next{successor(a, left, s, c), successor(b, right, s, c)};
                if (next.first.empty() && next.second.empty()) continue;
                auto [entry, added] = index.try_emplace(next, graph.size());
                if (added) {
                    graph.emplace_back();
                    labels.push_back(std::move(next));
                }
                graph[q].edges.push_back({entry->second, s, c});
                graph[entry->second].predecessors.push_back(q);
            }
        }
    }
    while (!accepting.empty()) {
        size_t q = accepting.front();
        accepting.pop_front();
        for (size_t previous : graph[q].predecessors) {
            if (graph[previous].live) continue;
            graph[previous].live = true;
            accepting.push_back(previous);
        }
    }
    return graph;
}

// Remove an overall nonzero scalar before elimination. This keeps coefficient
// growth manageable while leaving the spanned subspace unchanged.
void primitive(Vector& vector) {
    mpz_t exponent, divisor;
    mpz_inits(exponent, divisor, nullptr);
    for (const auto& value : vector) {
        if (!value.is_zero() && mpz_cmp(value.k, exponent) > 0) mpz_set(exponent, value.k);
    }
    for (auto& value : vector) {
        if (value.is_zero()) continue;
        value = value.rescale(exponent);
        mpz_set_ui(value.k, 0);
        for (mpz_srcptr part : {value.a, value.b, value.c, value.d}) mpz_gcd(divisor, divisor, part);
    }
    if (mpz_cmp_ui(divisor, 1) > 0) {
        for (auto& value : vector) {
            for (mpz_ptr part : {value.a, value.b, value.c, value.d}) mpz_divexact(part, part, divisor);
        }
    }
    mpz_clears(exponent, divisor, nullptr);
}

std::optional<State> insert(Basis& basis, Vector vector) {
    primitive(vector);
    for (State pivot = 0; pivot < vector.size(); ++pivot) {
        if (vector[pivot].is_zero()) continue;
        auto row = basis.find(pivot);
        if (row == basis.end()) {
            basis.emplace(pivot, std::move(vector));
            return pivot;
        }
        auto scale = row->second[pivot];
        auto factor = vector[pivot];
        for (State j = pivot; j < vector.size(); ++j) {
            vector[j] = scale * vector[j] - factor * row->second[j];
        }
        primitive(vector);
    }
    return std::nullopt;
}

void step(const SWTA& automaton, size_t offset, const Vector& vector,
          const Edge& edge, bool right, Vector& output) {
    for (State q = 0; q < automaton.number_of_states(); ++q) {
        if (vector[offset + q].is_zero()) continue;
        const auto& t = automaton.transitions[q][edge.symbol][edge.color];
        if (!t.is_present()) continue;
        for (const auto& [coef, target] : (right ? t.right : t.left).components) {
            output[offset + target] += vector[offset + q] * coef;
        }
    }
}

bool equal(const SWTA& a, const SWTA& b) {
    const auto graph = compare_domains(a, b);
    if (!graph) return false;
    if (!graph->front().live) return true;
    size_t middle = a.number_of_states();
    size_t width = middle + b.number_of_states();
    std::vector<Basis> spaces(graph->size());
    Vector roots(width);
    roots[a.initial_states.at(0)] = Coefficient::ONE();
    roots[middle + b.initial_states.at(0)] = -Coefficient::ONE();
    std::deque<std::pair<size_t, State>> pending{{0, *insert(spaces[0], std::move(roots))}};
    while (!pending.empty()) {
        const auto [q, pivot] = pending.front();
        pending.pop_front();
        const auto& row = spaces[q].at(pivot);
        const auto& node = graph->at(q);
        if (node.accepting) {
            Coefficient amplitude;
            for (const auto& value : row) amplitude += value;
            if (!amplitude.is_zero()) return false;
        }
        for (const auto& edge : node.edges) {
            if (!graph->at(edge.target).live) continue;
            for (bool right : {false, true}) {
                Vector output(width);
                step(a, 0, row, edge, right, output);
                step(b, middle, row, edge, right, output);
                auto discovered = insert(spaces[edge.target], std::move(output));
                if (discovered) pending.emplace_back(edge.target, *discovered);
            }
        }
    }
    return true;
}

}  // namespace equivalence
