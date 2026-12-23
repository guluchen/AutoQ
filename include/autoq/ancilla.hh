#ifndef AUTOQ_ANCILLA_HH
#define AUTOQ_ANCILLA_HH

#include <functional>
#include <iosfwd>
#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace AUTOQ {

// Internal operations in the generated selector wrapper, not input QASM.
struct AncillaShift {
    static constexpr auto forward = "AUTOQ_ANCILLA_SHIFT;";
    static constexpr auto backward = "AUTOQ_ANCILLA_SHIFT_DG;";
    int first_selector;
    int second_selector;
    std::vector<int> dirty_wires;
    std::vector<std::string> decomposition{}; // Empty means a direct SWTA rewrite.
};

enum class DirtyShift { LegacyGates, Direct, MatchedGates };

struct AncillaCheck {
    std::string circuit;
    std::vector<bool> fixed_zero;
    int original_width;
    std::vector<int> wire_to_level{};
    std::optional<AncillaShift> shift{};
    std::vector<bool> preserve_basis{}; // Match the input color at these output levels.
    std::optional<int> basis_selector{}; // Physical wire selecting the Z or X obligation.
};

struct AncillaRegisterCheck {
    std::string circuit;
    std::vector<bool> fixed_zero;
    std::vector<int> wire_to_level;
    std::vector<std::pair<int, int>> pairs;
};

// Resolve zero-based flat indices or register references such as anc[0].
AncillaCheck make_ancilla_check(const std::string& filename,
                                const std::vector<std::string>& clean,
                                const std::vector<std::string>& dirty,
                                DirtyShift shift_mode = DirtyShift::LegacyGates);

// Parse once and visit the two clean checks for each dirty target.
void for_each_dirty_check(const std::string& filename, const std::vector<std::string>& clean,
                          const std::vector<std::string>& dirty,
                          const std::function<void(AncillaCheck, const std::string&, bool)>& visit);

// Losslessly compact product pre/post graphs for all 2m checks. Each target's
// Z and X checks share the same specifications and wire ordering.
void write_2m_specification_pack(std::ostream& output, const std::string& filename,
                                 const std::vector<std::string>& clean,
                                 const std::vector<std::string>& dirty, bool no_reorder);

// Check the entire dirty register in the computational basis and in |+...+>.
std::pair<AncillaCheck, AncillaCheck> make_register_dirty_checks(
    const std::string& filename, const std::vector<std::string>& clean,
    const std::vector<std::string>& dirty);

// Combine both register-wide checks with a selector qubit.
AncillaCheck make_selector_dirty_check(const std::string& filename,
                                       const std::vector<std::string>& clean,
                                       const std::vector<std::string>& dirty);

AncillaRegisterCheck make_ancilla_register_check(const std::string& filename,
                                                const std::string& register_name);

} // namespace AUTOQ

#endif
