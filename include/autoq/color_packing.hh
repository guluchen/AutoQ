#ifndef AUTOQ_COLOR_PACKING_HH
#define AUTOQ_COLOR_PACKING_HH

#include <string_view>
#include <vector>

namespace AUTOQ {

struct ColorPacking {
    int gate;
    std::vector<unsigned> source_widths;
    // Each output level lists the zero-based source color bits it reads.
    // A color's tag bit index encodes these bits, most significant first.
    std::vector<std::vector<unsigned>> target_bits;
};

template <typename> struct Automata;
namespace Symbol { struct Concrete; }

// gate:source-widths:target-bit-groups. In the CLI, source bits are one-based,
// '+' joins bits at a level, '/' separates levels and '-' denotes no bits.
ColorPacking parse_color_packing(std::string_view text);

// The RHS of same-color inclusion may allow colors outside the LHS palette.
// Those extra colors can be dropped because they cannot match an LHS run.
enum class ColorPalette { Require, Project };
void pack_colors(Automata<Symbol::Concrete>& aut, const ColorPacking& packing,
                 ColorPalette palette = ColorPalette::Require);

inline constexpr char color_packing_parameter[] = "pack-colors";

} // namespace AUTOQ

#endif
