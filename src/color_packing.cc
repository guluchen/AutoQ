#include "autoq/color_packing.hh"

#include "autoq/aut_description.hh"
#include "autoq/error.hh"

#include <algorithm>
#include <bit>
#include <charconv>
#include <limits>
#include <optional>
#include <tuple>

namespace AUTOQ {
namespace {

using Aut = ConcreteAutomata;
using Tag = Aut::Tag;
using State = Aut::State;
using SymbolType = Aut::Symbol;
using NodeId = std::size_t;

constexpr unsigned max_color_width = 6; // A tag has one bit per color.
constexpr unsigned terminal_variable = std::numeric_limits<unsigned>::max();
constexpr NodeId missing = 0;
constexpr State no_state = -1;

std::vector<std::string_view> split(std::string_view text, char delimiter) {
    std::vector<std::string_view> fields;
    for (auto end = text.find(delimiter); end != text.npos; end = text.find(delimiter)) {
        fields.push_back(text.substr(0, end));
        text.remove_prefix(end + 1);
    }
    fields.push_back(text);
    return fields;
}

unsigned positive_number(std::string_view text) {
    unsigned result = 0;
    auto end = text.data() + text.size();
    auto parsed = std::from_chars(text.data(), end, result);
    if (parsed.ec != std::errc{} || parsed.ptr != end || result == 0)
        THROW_AUTOQ_ERROR("Expected a positive integer in the color packing schedule.");
    return result;
}

Tag color_mask(unsigned width) {
    const unsigned colors = 1u << width;
    return std::numeric_limits<Tag>::max() >> (std::numeric_limits<Tag>::digits - colors);
}

void validate_schedule(const ColorPacking& packing) {
    if (packing.target_bits.size() != packing.source_widths.size())
        THROW_AUTOQ_ERROR("Color packing must preserve the number of qubit levels.");
    unsigned color_bits = 0;
    for (auto width : packing.source_widths) {
        if (width > max_color_width)
            THROW_AUTOQ_ERROR("A source level can read at most six color bits.");
        color_bits += width;
    }
    std::vector<bool> used(color_bits);
    for (const auto& group : packing.target_bits) {
        if (group.size() > max_color_width)
            THROW_AUTOQ_ERROR("A packed level can read at most six color bits.");
        for (auto bit : group) {
            if (bit >= color_bits || used[bit])
                THROW_AUTOQ_ERROR("Each source color bit must occur once in the target schedule.");
            used[bit] = true;
        }
    }
    if (std::find(used.begin(), used.end(), false) != used.end())
        THROW_AUTOQ_ERROR("Color packing must preserve every source color bit.");
}

// The DAG reads source color bits and qubit branches in source depth order.
// Restricting it by the target order shares residuals across colors and paths.
struct DecisionDag {
    struct Node {
        unsigned variable;
        NodeId low;
        NodeId high;
    };

    std::vector<Node> nodes{{terminal_variable, 0, 0}};
    std::vector<SymbolType> symbols{};
    std::map<SymbolType, NodeId> terminals{};
    std::map<std::tuple<unsigned, NodeId, NodeId>, NodeId> decisions{};
    std::map<std::tuple<NodeId, unsigned, bool>, NodeId> restrictions{};

    NodeId terminal(const SymbolType& symbol) {
        auto [it, inserted] = terminals.try_emplace(symbol, nodes.size());
        if (inserted) {
            nodes.push_back({terminal_variable, symbols.size(), 0});
            symbols.push_back(symbol);
        }
        return it->second;
    }

    NodeId decision(unsigned variable, NodeId low, NodeId high) {
        if (low == high)
            return low;
        auto [it, inserted] = decisions.try_emplace({variable, low, high}, nodes.size());
        if (inserted)
            nodes.push_back({variable, low, high});
        return it->second;
    }

    NodeId restrict(NodeId root, unsigned variable, bool high) {
        const auto node = nodes[root]; // Recursion may grow nodes.
        if (node.variable > variable)
            return root;
        if (node.variable == variable)
            return high ? node.high : node.low;

        auto key = std::make_tuple(root, variable, high);
        auto found = restrictions.find(key);
        if (found != restrictions.end())
            return found->second;
        auto low_child = restrict(node.low, variable, high);
        auto high_child = restrict(node.high, variable, high);
        auto result = decision(node.variable, low_child, high_child);
        restrictions.emplace(key, result);
        return result;
    }
};

struct InputRules {
    int depth = -1;
    std::vector<const Aut::StateVector*> choices{};
    std::optional<SymbolType> leaf{};
};

struct PackingBuilder {
    using Pair = std::pair<State, State>;
    using Signature = std::vector<Pair>;

    const int width;
    std::vector<std::vector<unsigned>> source_variables;
    std::vector<std::vector<unsigned>> target_variables;
    std::vector<unsigned> branches;
    DecisionDag dag{};
    std::map<State, InputRules> input{};
    std::map<State, NodeId> encoded{};
    std::vector<std::map<NodeId, State>> emitted;
    std::vector<std::map<Signature, State>> interned;
    Aut::TopDownTransitions transitions{};
    State next_state = 0;

    PackingBuilder(const Aut& aut, const ColorPacking& packing, ColorPalette palette)
        : width(aut.qubitNum), source_variables(width), target_variables(width), branches(width),
          emitted(width + 1), interned(width) {
        std::vector<unsigned> color_variables;
        unsigned next_variable = 0;
        for (int depth = 0; depth < width; ++depth) {
            for (unsigned i = 0; i < packing.source_widths[depth]; ++i) {
                source_variables[depth].push_back(next_variable);
                color_variables.push_back(next_variable++);
            }
            branches[depth] = next_variable++;
        }
        for (int depth = 0; depth < width; ++depth) {
            for (auto bit : packing.target_bits[depth])
                target_variables[depth].push_back(color_variables[bit]);
        }
        for (const auto& [symbol_tag, states] : aut.transitions) {
            const auto& symbol = symbol_tag.symbol();
            int depth = width;
            if (symbol.is_internal()) {
                const auto qubit = symbol.qubit();
                if (qubit < 1 || qubit > width)
                    THROW_AUTOQ_ERROR("Color packing needs qubit labels in their original depth order.");
                depth = qubit.convert_to<int>() - 1;
            }
            const unsigned bits = depth == width ? 0 : packing.source_widths[depth];
            const auto allowed = color_mask(bits);
            if (palette == ColorPalette::Require && (symbol_tag.tag() & ~allowed))
                THROW_AUTOQ_ERROR("The source LSTA has colors outside the specified palette.");
            const auto mask = symbol_tag.tag() & allowed;
            if (mask == 0)
                continue;
            for (const auto& [state, child_sets] : states) {
                if (child_sets.size() != 1 || child_sets.begin()->size() != (depth == width ? 0u : 2u))
                    THROW_AUTOQ_ERROR("Color packing needs deterministic binary transitions by color.");
                auto& rules = input[state];
                if (rules.depth != -1 && rules.depth != depth)
                    THROW_AUTOQ_ERROR("A state occurs at multiple depths in the source LSTA.");
                rules.depth = depth;
                if (depth == width) {
                    if (rules.leaf)
                        THROW_AUTOQ_ERROR("Multiple leaf values for the same state and color.");
                    rules.leaf = symbol;
                    continue;
                }
                rules.choices.resize(1u << bits);
                for (auto remaining = mask; remaining; remaining &= remaining - 1) {
                    auto& choice = rules.choices[std::countr_zero(remaining)];
                    if (choice)
                        THROW_AUTOQ_ERROR("Multiple transitions for the same state and color.");
                    choice = &*child_sets.begin();
                }
            }
        }
    }

    NodeId encode(State state, int depth) {
        auto rules = input.find(state);
        if (rules == input.end())
            return missing;
        const auto& rule = rules->second;
        if (rule.depth != depth)
            THROW_AUTOQ_ERROR("Color packing needs a layered LSTA.");
        auto found = encoded.find(state);
        if (found != encoded.end())
            return found->second;
        if (depth == width) {
            auto root = dag.terminal(*rule.leaf);
            encoded.emplace(state, root);
            return root;
        }

        std::vector<NodeId> choices(rule.choices.size(), missing);
        for (std::size_t i = 0; i < choices.size(); ++i) {
            if (const auto* children = rule.choices[i]) {
                auto low = encode((*children)[0], depth + 1);
                auto high = encode((*children)[1], depth + 1);
                choices[i] = dag.decision(branches[depth], low, high);
            }
        }
        const auto& variables = source_variables[depth];
        for (std::size_t count = choices.size(); count > 1; count /= 2) {
            auto variable = variables[std::countr_zero(count) - 1];
            for (std::size_t i = 0; i < count / 2; ++i)
                choices[i] = dag.decision(variable, choices[2 * i], choices[2 * i + 1]);
        }
        encoded.emplace(state, choices.front());
        return choices.front();
    }

    State emit(NodeId root, int depth) {
        if (root == missing)
            return no_state;
        auto& cache = emitted[depth];
        auto found = cache.find(root);
        if (found != cache.end())
            return found->second;
        if (depth == width) {
            const auto& node = dag.nodes[root];
            if (node.variable != terminal_variable)
                THROW_AUTOQ_ERROR("A color packing decision remained at the leaf.");
            auto state = next_state++;
            transitions[{dag.symbols[node.low], 1}][state].insert(Aut::StateVector{});
            cache.emplace(root, state);
            return state;
        }

        const auto& variables = target_variables[depth];
        Signature pairs(1u << variables.size(), {no_state, no_state});
        std::map<Pair, Tag> by_children;
        for (unsigned color = 0; color < pairs.size(); ++color) {
            auto selected = root;
            for (std::size_t bit = 0; bit < variables.size(); ++bit) {
                const bool high = (color >> (variables.size() - bit - 1)) & 1u;
                selected = dag.restrict(selected, variables[bit], high);
            }
            auto left = emit(dag.restrict(selected, branches[depth], false), depth + 1);
            auto right = emit(dag.restrict(selected, branches[depth], true), depth + 1);
            // A color word can accept a tree only if both branches have a run.
            if (left != no_state && right != no_state) {
                pairs[color] = {left, right};
                by_children[pairs[color]] |= Tag{1} << color;
            }
        }
        State state = no_state;
        if (!by_children.empty()) {
            auto [it, inserted] = interned[depth].try_emplace(std::move(pairs), next_state);
            state = it->second;
            if (inserted) {
                ++next_state;
                for (const auto& [children, tag] : by_children) {
                    transitions[{SymbolType(depth + 1), tag}][state].insert(
                        {children.first, children.second});
                }
            }
        }
        cache.emplace(root, state);
        return state;
    }
};

} // namespace

ColorPacking parse_color_packing(std::string_view text) {
    const auto fields = split(text, ':');
    if (fields.size() != 3)
        THROW_AUTOQ_ERROR("Expected gate:source-widths:target-bit-groups for --pack-colors.");
    const auto gate = positive_number(fields[0]);
    if (gate > static_cast<unsigned>(std::numeric_limits<int>::max()))
        THROW_AUTOQ_ERROR("Color packing gate index is too large.");
    ColorPacking packing{static_cast<int>(gate), {}, {}};
    for (char bit_width : fields[1]) {
        if (bit_width < '0' || bit_width > '6')
            THROW_AUTOQ_ERROR("Source color widths must be digits from 0 to 6.");
        packing.source_widths.push_back(static_cast<unsigned>(bit_width - '0'));
    }
    for (auto level : split(fields[2], '/')) {
        auto& group = packing.target_bits.emplace_back();
        if (level == "-")
            continue;
        for (auto bit_spec : split(level, '+'))
            group.push_back(positive_number(bit_spec) - 1);
    }
    validate_schedule(packing);
    return packing;
}

void pack_colors(Aut& aut, const ColorPacking& packing, ColorPalette palette) {
    validate_schedule(packing);
    if (aut.hasLoop || packing.source_widths.size() != static_cast<std::size_t>(aut.qubitNum))
        THROW_AUTOQ_ERROR("Color packing needs a schedule with one entry per qubit in an acyclic LSTA.");
    PackingBuilder builder(aut, packing, palette);
    Aut::StateVector roots;
    for (auto root : aut.finalStates) {
        auto state = builder.emit(builder.encode(root, 0), 0);
        if (state != no_state && std::find(roots.begin(), roots.end(), state) == roots.end())
            roots.push_back(state);
    }
    aut.transitions = std::move(builder.transitions);
    aut.finalStates = std::move(roots);
    aut.stateNum = builder.next_state;
    aut.remove_useless();
}

} // namespace AUTOQ
