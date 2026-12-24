#ifndef _AUTOQ_INCLUSION_BFS_HH_
#define _AUTOQ_INCLUSION_BFS_HH_

/**
 * The graph search shared by the Concrete and Symbolic inclusion checks.
 *
 * A vertex is a set of cells; a cell maps each state of A to the set of
 * states of B that must accept the same trees. The search enumerates the
 * synchronized combinations of A's transitions and, for each, the
 * combinations of B's transitions that can follow them.
 *
 * The parts that differ between the variants are delegated to LeafPolicy:
 *   void begin_vertex();                          // a new successor vertex is started
 *   bool leaf_pairs_consistent(const LeafPairs&); // extra check on a combination of B's transitions
 *   void record_feasible(const LeafPairs&);       // a consistent combination was found
 *   bool leaf_vertex_fails(const Aut&, const Aut&, bool has_match); // decide a leaf vertex
 * where LeafPairs is std::set<std::pair<Symbol, Symbol>> (A's leaf symbol, B's leaf symbol).
 */
#include <bit>
#include <limits>
#include <map>
#include <queue>
#include <set>
#include <vector>
#include <type_traits>
#include "autoq/inclusion_common.hh"
#include "autoq/aut_description.hh"

namespace AUTOQ {

template <typename Symbol, typename LeafPolicy>
bool inclusion_bfs_holds(
    const AUTOQ::Automata<Symbol>& autA,
    const AUTOQ::Automata<Symbol>& autB,
    std::vector<std::map<typename AUTOQ::Automata<Symbol>::SymbolTag, typename AUTOQ::Automata<Symbol>::StateVector>>& transA,
    std::vector<std::map<Symbol, std::map<typename AUTOQ::Automata<Symbol>::Tag, typename AUTOQ::Automata<Symbol>::StateVector>>>& transB,
    LeafPolicy& policy,
    InclusionMode mode)
{
    using Aut = AUTOQ::Automata<Symbol>;
    const bool ignore_zero_runs = mode == InclusionMode::SameColorNonzero;
    const bool same_color_sequence = mode != InclusionMode::IndependentColors;
    constexpr auto any_color = std::numeric_limits<typename Aut::Tag>::max();
    // With no roots B accepts nothing. A symbolic A may still have no feasible inputs.
    // Physical inclusion instead checks whether A has any nonzero run.
    if (autB.finalStates.empty() && !ignore_zero_runs) {
        if (autA.empty()) return true;
        return same_color_sequence && !policy.leaf_vertex_fails(autA, autB, false);
    }
    // Main Routine: Graph Traversal
    typedef std::map<typename Aut::State, typename Aut::StateSet> Cell;
    typedef std::set<Cell> Vertex;
    std::set<Vertex> created; // Remember created configurations.
    std::queue<Vertex> bfs; // the queue used for traversing the graph
    Vertex vertex; // current vertex data structure
    // Construct source vertices.
    for (const auto &qA : autA.finalStates) {
        vertex = Vertex();
        if (ignore_zero_runs && autB.finalStates.empty())
            vertex.insert(Cell({{qA, {}}}));
        for (const auto &qB : autB.finalStates) {
            vertex.insert(Cell({{qA, {qB}}}));
        }
        assert(!created.contains(vertex));
        created.insert(vertex);
        bfs.push(vertex);
        INCLUSION_DEBUG("CREATE SOURCE VERTEX: " << AUTOQ::Util::Convert::ToString(vertex));
    }
    // Start the BFS!
    while (!bfs.empty()) {
        vertex = bfs.front();
        INCLUSION_DEBUG("EXTRACT VERTEX: " << AUTOQ::Util::Convert::ToString(vertex));
        bfs.pop();
        // Select one outgoing transition per active state of A.
        std::map<typename Aut::State, typename std::map<typename Aut::SymbolTag, typename Aut::StateVector>::iterator> A_transition_combinations;
        for (const auto& qA_qBs : *(vertex.begin())) {
            auto qA = qA_qBs.first;
            if (transA[qA].empty()) break;
            A_transition_combinations[qA] = transA[qA].begin();
        }
        if (A_transition_combinations.size() != vertex.begin()->size()) continue;
        const auto process_combination = [&](typename Aut::Tag colors) -> bool {
            bool is_leaf_vertex = true;
            for (const auto& choice : A_transition_combinations) {
                if (!choice.second->second.empty()) {
                    is_leaf_vertex = false;
                    break;
                }
            }
            // The selected A transitions cover the active states of this
            // synchronized run. At a leaf, skip only a whole zero vector.
            // In particular, a zero run need not match B's store or colors.
            if constexpr (std::is_same_v<Symbol, AUTOQ::Symbol::Concrete>) {
                if (ignore_zero_runs && is_leaf_vertex) {
                    bool all_zero = true;
                    for (const auto& choice : A_transition_combinations) {
                        if (!choice.second->first.symbol().complex.isZero()) {
                            all_zero = false;
                            break;
                        }
                    }
                    if (all_zero) return true; // This combination, not the entire search.
                }
            }
            auto remaining_colors = colors;
            while (remaining_colors != 0) {
                // A transition combination can admit several colors. In same-sequence mode,
                // each color has its own set of possible B runs and must be checked separately.
                const auto allowed_b_colors = same_color_sequence ? std::bit_floor(remaining_colors) : any_color;
                remaining_colors &= ~allowed_b_colors;
                Vertex vertex2;
                bool vertex_fail = true; // is_leaf_vertex
                policy.begin_vertex();
                for (const auto &cell : vertex) {
                    INCLUSION_DEBUG("EXTRACT CELL: " << AUTOQ::Util::Convert::ToString(cell));
                    Cell cell2;
                    bool cell_fail = false; // is_leaf_vertex
                    bool have_listed_all_combinationsB = false;

                    // The following loop is used to build all possible transition combinations of B,
                    // given the cell (set) of constraints, each of which describes "some A's state <==> some B's states".
                    std::map<typename Aut::State, std::set<Symbol>> As_symbols_associated_with_Bs_states;
                    std::map<typename Aut::State, std::map<typename Aut::Symbol, typename std::map<typename Aut::Tag, typename Aut::StateVector>::iterator>> B_transition_combinations_data;
                    std::map<typename Aut::State, typename Aut::Symbol> B_transition_combinations;
                    for (const auto &kv : A_transition_combinations) { // simply loop through all qA's in this cell
                        const auto &qA = kv.first;
                        const auto &fc_in = *(kv.second); // the currently picked transition for qA
                        const auto &desired_symbol = fc_in.first.symbol(); // the corresponding symbol
                        const auto &inA = fc_in.second; // the current input vector for qA
                        for (const auto &s : inA) {
                            cell2[s]; // Leave room for B's states for each A's child state.
                        }
                        if (cell.at(qA).empty()) {
                            // If qB has no states corresponding to qA,
                            // simply construct the unique cell without B's states!
                            have_listed_all_combinationsB = true;
                            // Do NOT use break; here to avoid interrupting
                            // the process of building cell2 completely.
                        }
                        for (const auto &qB : cell.at(qA)) {
                            As_symbols_associated_with_Bs_states[qB].insert(desired_symbol);
                            if (desired_symbol.is_internal()) {
                                typename Aut::Symbol desired_symbol2(desired_symbol.qubit());
                                if (transB[qB].find(desired_symbol2) == transB[qB].end()) {
                                    // If qB has no transitions with the desired symbol,
                                    // simply construct the unique cell without B's states!
                                    have_listed_all_combinationsB = true;
                                    // Do NOT use break; here to avoid interrupting
                                    // the process of building cell2 completely.
                                } else if (!B_transition_combinations_data[qB].empty() && B_transition_combinations_data[qB].begin()->first != desired_symbol2) {
                                    // If qB is enforced to take two different symbols together,
                                    // simply construct the unique cell without B's states!
                                    have_listed_all_combinationsB = true;
                                    // Do NOT use break; here to avoid interrupting
                                    // the process of building cell2 completely.
                                } else {
                                    B_transition_combinations_data[qB][desired_symbol2] = transB[qB][desired_symbol2].begin();
                                }
                            } else { // if (desired_symbol.is_leaf()) {
                                for (auto &predicate_v : transB[qB]) {
                                    const auto &predicate = predicate_v.first;
                                    if (predicate.is_leaf())
                                        B_transition_combinations_data[qB][predicate] = predicate_v.second.begin();
                                }
                            }
                            if (B_transition_combinations_data[qB].empty()) {
                                have_listed_all_combinationsB = true;
                            }
                        }
                        // Do NOT use break; here to avoid interrupting
                        // the process of building cell2 completely.
                    }
                    if (have_listed_all_combinationsB) { // No possible combination exists!
                        cell_fail = true; // is_leaf_vertex
                        vertex2.insert(cell2);
                        INCLUSION_DEBUG("PUSH CELL: " << AUTOQ::Util::Convert::ToString(cell2) << " TO THE NEW VERTEX.");
                    } else {
                        for (const auto &kv : B_transition_combinations_data) {
                            assert(!kv.second.empty());
                            B_transition_combinations[kv.first] = kv.second.begin()->first;
                        }
                    } // mutually exclusive with the following loop
                    bool at_least_one_feasible_combination_in_the_following_while_loop = false;
                    while (!have_listed_all_combinationsB) { // Construct one new cell for each possible combination of B's transitions.
                        for (auto &kv : cell2) { // Initialize the current cell.
                            kv.second.clear();
                        }
                        /*************************************************************/
                        // Check if the current combination is color-consistent.
                        // If not, simply construct the unique cell without B's states!
                        auto all_used_colors = allowed_b_colors;
                        INCLUSION_DEBUG("B's CURRENTLY CONSIDERED TRANSITIONS: ");
                        std::set<std::pair<Symbol, Symbol>> leaf_pairs_of_one_new_cell;
                        for (const auto &kv : B_transition_combinations) { // Print the current combination
                            INCLUSION_DEBUG(AUTOQ::Util::Convert::ToString(kv.second)
                                + "[" + AUTOQ::Util::Convert::ToString(B_transition_combinations_data.at(kv.first).at(kv.second)->first) + "]"
                                + AUTOQ::Util::Convert::ToString(B_transition_combinations_data.at(kv.first).at(kv.second)->second)
                                + " -> " + AUTOQ::Util::Convert::ToString(kv.first));
                            all_used_colors &= B_transition_combinations_data.at(kv.first).at(kv.second)->first;
                            for (const auto &desired_symbol : As_symbols_associated_with_Bs_states.at(kv.first))
                                leaf_pairs_of_one_new_cell.insert({desired_symbol, kv.second});
                        }
                        bool color_consistent2 = (all_used_colors != 0) && policy.leaf_pairs_consistent(leaf_pairs_of_one_new_cell);
                        /*****************************************/
                        /*************************************************************/
                        INCLUSION_DEBUG("ARE " << (color_consistent2 ? "" : "NOT ") << "COLOR-CONSISTENT.");
                        // If consistent, equivalize the two input vectors of each equivalent transition pair.
                        if (color_consistent2) {
                            policy.record_feasible(leaf_pairs_of_one_new_cell);
                            at_least_one_feasible_combination_in_the_following_while_loop = true;
                            for (const auto &kv : A_transition_combinations) {
                                const auto &qA = kv.first;
                                const auto &inA = kv.second->second; // the current input vector for qA
                                for (const auto &qB : cell.at(qA)) {
                                    const auto &inB = B_transition_combinations_data.at(qB).at(B_transition_combinations.at(qB))->second; // the current input vector for qB
                                    assert(inA.size() == inB.size()); // one function symbol has only one arity.
                                    for (unsigned i=0; i<inA.size(); i++) {
                                        cell2[inA.at(i)].insert(inB.at(i));
                                    }
                                }
                            }
                        }
                        vertex2.insert(cell2);
                        INCLUSION_DEBUG("PUSH CELL: " << AUTOQ::Util::Convert::ToString(cell2) << " TO THE NEW VERTEX.");

                        // Increment indices
                        for (auto it = B_transition_combinations.rbegin(); it != B_transition_combinations.rend(); it++) {
                            // std::cout << AUTOQ::Util::Convert::ToString(*(it->second.begin()->second.second)) << "\n";
                            // std::cout << AUTOQ::Util::Convert::ToString(*std::prev(it->second.begin()->second.first.end(), 1)) << "\n";
                            // std::cout << AUTOQ::Util::Convert::ToString(it->second.begin()->second.second) << "\n";
                            // std::cout << &*(it->second.begin()->second.second) << "\n";
                            // std::cout << &*std::next(it->second.begin()->second.second, 1) << "\n";
                            // std::cout << &*(it->second.begin()->second.first.end()) << "\n";
                            const auto &q = it->first;
                            const auto &f = it->second;
                            if (std::next(B_transition_combinations_data.at(q).at(f), 1) != transB[q][f].end()) {
                                B_transition_combinations_data.at(q).at(f)++;
                                break;
                            } else {
                                B_transition_combinations_data.at(q).at(f) = transB[q][f].begin();
                                auto it2 = std::next(B_transition_combinations_data.at(q).find(f));
                                if (it2 != B_transition_combinations_data.at(q).end()) {
                                    it->second = it2->first;
                                    break;
                                } else {
                                    it->second = B_transition_combinations_data.at(q).begin()->first;
                                    if (it == std::prev(B_transition_combinations.rend(), 1)) { // position equivalent to .begin()
                                        have_listed_all_combinationsB = true;
                                        break; // All combinations have been generated
                                    }
                                }
                            }
                        }
                    }
                    if (!at_least_one_feasible_combination_in_the_following_while_loop) { // No possible combination exists!
                        cell_fail = true; // is_leaf_vertex
                    }
                    if (!cell_fail) { // is_leaf_vertex
                        vertex_fail = false;
                    }
                }
                if (is_leaf_vertex) { // only when considering some particular transitions
                    INCLUSION_DEBUG("THE VERTEX: " << AUTOQ::Util::Convert::ToString(vertex2) << " LEADS A TO NOTHING OF STATES, SO WE SHALL NOT PUSH THIS VERTEX BUT CHECK IF B HAS POSSIBLE SIMULTANEOUS TRANSITION COMBINATIONS LEADING TO THIS VERTEX.");
                    if ((vertex_fail && !same_color_sequence) || policy.leaf_vertex_fails(autA, autB, !vertex_fail)) {
                        INCLUSION_DEBUG("UNFORTUNATELY B HAS NO POSSIBLE TRANSITION COMBINATIONS, SO THE INCLUSION DOES NOT HOLD :(");
                        return false;
                    }
                } else if (created.contains(vertex2)) {
                    INCLUSION_DEBUG("THE VERTEX: " << AUTOQ::Util::Convert::ToString(vertex2) << " HAS BEEN CREATED BEFORE.");
                } else {
                    created.insert(vertex2);
                    bfs.push(vertex2);
                    INCLUSION_DEBUG("BUILD EDGE: " << AUTOQ::Util::Convert::ToString(vertex) << " -> " << AUTOQ::Util::Convert::ToString(vertex2));
                }
            }

            return true;
        };

        // The stack holds the common colors of each prefix of the current
        // selection. An empty intersection cannot recover at a later state.
        std::vector<typename Aut::Tag> prefix_colors{any_color};
        prefix_colors.reserve(A_transition_combinations.size() + 1);
        auto choice = A_transition_combinations.begin();
        for (;;) {
            if (choice == A_transition_combinations.end()) {
                if (!process_combination(prefix_colors.back())) return false;
            } else {
                auto& candidates = transA[choice->first];
                if (choice->second != candidates.end()) {
                    const auto common = prefix_colors.back() & choice->second->first.tag();
                    if (common == 0) {
                        ++choice->second;
                    } else {
                        prefix_colors.push_back(common);
                        ++choice;
                    }
                    continue;
                }
                choice->second = candidates.begin();
            }
            if (choice == A_transition_combinations.begin()) break;
            --choice;
            prefix_colors.pop_back();
            ++choice->second;
        }
    }
    INCLUSION_DEBUG("FORTUNATELY FOR EACH (MAXIMAL) PATH B HAS POSSIBLE SIMULTANEOUS TRANSITION COMBINATIONS, SO THE INCLUSION DOES HOLD :)");
    return true;
}

}  // namespace AUTOQ

#endif
