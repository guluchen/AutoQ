#ifndef AUTOQ_ANCILLA_HH
#define AUTOQ_ANCILLA_HH

#include <functional>
#include <string>
#include <utility>
#include <vector>

namespace AUTOQ {

struct AncillaCheck {
    std::string circuit;
    std::vector<bool> fixed_zero;
    int original_width;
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
                                const std::vector<std::string>& dirty);

// Parse once and visit the two clean checks for each dirty target.
void for_each_dirty_check(const std::string& filename, const std::vector<std::string>& clean,
                          const std::vector<std::string>& dirty,
                          const std::function<void(AncillaCheck, const std::string&, bool)>& visit);

AncillaRegisterCheck make_ancilla_register_check(const std::string& filename,
                                                const std::string& register_name);

} // namespace AUTOQ

#endif
