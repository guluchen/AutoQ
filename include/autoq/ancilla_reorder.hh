#ifndef AUTOQ_ANCILLA_REORDER_HH
#define AUTOQ_ANCILLA_REORDER_HH

#include "autoq/aut_description.hh"
#include <cstdint>
#include <functional>
#include <optional>

namespace AUTOQ {

// Applies the same permutation to gates and to both product specifications.
// Returns the before/after gate span sums, or nullopt for unsupported inputs.
// If required, an unsupported input is reported as an error.
std::optional<std::pair<std::uint64_t, std::uint64_t>> reorder_ancilla_check(
    const std::string& circuit, ConcreteAutomata& pre, ConcreteAutomata& post,
    std::vector<int>& wire_to_level, bool required = false);

// Pinned levels retain their positions in the incoming specifications.
std::optional<std::pair<std::uint64_t, std::uint64_t>> reorder_ancilla_check(
    std::istream& circuit, ConcreteAutomata& pre, ConcreteAutomata& post,
    std::vector<int>& wire_to_level, bool required = false,
    const std::vector<bool>& pinned_levels = {});

std::pair<ConcreteAutomata, ConcreteAutomata> make_ancilla_specifications(
    const std::vector<bool>& fixed_zero, const std::vector<bool>& preserve_basis = {});

// The selector occupies the first level. Its input color selects the
// computational-basis obligation (0) or the uniform-superposition obligation (1).
std::pair<ConcreteAutomata, ConcreteAutomata> make_selector_ancilla_specifications(
    const std::vector<bool>& fixed_zero, const std::vector<bool>& preserve_basis);

// Allow arbitrary amplitudes except where both of these zero-based levels are one.
ConcreteAutomata prohibit_joint_one(int width, int first, int second);

// Reads interactions using the same QASM operands and level mapping as execution.
std::optional<std::vector<std::vector<int>>> read_straight_line_interactions(
    std::istream& circuit, const std::vector<int>& wire_to_level);

// The 2m checks differ only by the fixed target and single-qubit Hadamards.
// Reuse their shared interaction graph and unpinned ordering candidates.
void for_each_2m_order(std::istream& circuit, const std::vector<bool>& clean,
                       const std::vector<int>& dirty, bool no_reorder,
                       const std::function<void(std::size_t, const std::vector<int>&)>& visit);

} // namespace AUTOQ

#endif
