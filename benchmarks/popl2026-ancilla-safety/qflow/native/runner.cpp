#include "predefined_automata.hpp"
#include "swta_builders.hpp"
#include "equivalence.hpp"

#include <algorithm>
#include <array>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>

using Coefficient = Algebraic_Complex_Number;

// Use an even exponent for a unique dyadic polynomial in the basis 1,w,w²,w³.
std::string coefficient_key(const Coefficient& input) {
    Coefficient value(input);
    if (mpz_odd_p(value.k)) {
        mpz_t exponent;
        mpz_init(exponent);
        mpz_add_ui(exponent, value.k, 1);
        auto rescaled = value.rescale(exponent);
        mpz_set(rescaled.k, exponent);
        mpz_clear(exponent);
        value = rescaled;
    }
    value.normalize();
    std::string key;
    for (mpz_srcptr part : {value.a, value.b, value.c, value.d, value.k}) {
        std::vector<char> digits(mpz_sizeinbase(part, 10) + 2);
        mpz_get_str(digits.data(), 10, part);
        if (!key.empty()) key += ',';
        key += digits.data();
    }
    return key;
}

Linear_Form quotient_form(const Linear_Form& form, const std::vector<State>& blocks) {
    std::map<State, Coefficient> weights;
    for (const auto& [coef, target] : form.components) weights[blocks[target]] += coef;
    Linear_Form result;
    // Presence, even with weight zero, constrains the accepted suffix language.
    for (const auto& [target, coef] : weights) result.components.emplace_back(coef, target);
    return result;
}

std::string signature(const Linear_Form& form, const std::vector<State>& blocks) {
    std::string result = "[";
    for (const auto& [coef, target] : quotient_form(form, blocks).components) {
        result += std::to_string(target) + ":" + coefficient_key(coef) + ";";
    }
    return result + "]";
}

// A weighted bisimulation quotient that preserves both support and weights.
SWTA compact(const SWTA& input) {
    std::vector<State> blocks(input.number_of_states());
    for (State q = 0; q < blocks.size(); ++q) {
        blocks[q] = input.states_with_leaf_transitions.get_bit_value(q);
    }
    for (;;) {
        std::map<std::string, State> index;
        std::vector<State> refined(blocks.size());
        std::vector<State> representatives;
        for (State q = 0; q < blocks.size(); ++q) {
            std::string key = std::to_string(blocks[q]);
            for (const auto& symbol : input.transitions[q]) {
                for (const auto& transition : symbol) {
                    key += transition.is_present()
                        ? signature(transition.left, blocks) + signature(transition.right, blocks)
                        : "-";
                }
            }
            auto [entry, inserted] = index.try_emplace(std::move(key), index.size());
            if (inserted) representatives.push_back(q);
            refined[q] = entry->second;
        }
        if (refined == blocks) {
            SWTA::Transition_Builder builder(input.get_metadata());
            std::vector<State> leaves;
            for (State block = 0; block < representatives.size(); ++block) {
                State q = representatives[block];
                if (input.states_with_leaf_transitions.get_bit_value(q)) leaves.push_back(block);
                for (Internal_Symbol s = 0; s < input.number_of_internal_symbols(); ++s) {
                    for (Color c = 0; c < input.number_of_colors(); ++c) {
                        const auto& t = input.transitions[q][s][c];
                        if (!t.is_present()) continue;
                        auto left = quotient_form(t.left, blocks);
                        auto right = quotient_form(t.right, blocks);
                        builder.add_transition(block, s, c, SWTA::Transition(left, right));
                    }
                }
            }
            return SWTA(builder.build(representatives.size()), {blocks[input.initial_states.at(0)]}, leaves);
        }
        blocks = std::move(refined);
    }
}

using Size = std::array<u64, 3>;

Size measure(const SWTA& value) {
    Size counts{value.number_of_states(), 0, 0};
    for (const auto& state : value.transitions) {
        for (const auto& symbol : state) {
            for (const auto& transition : symbol) {
                if (!transition.is_present()) continue;
                ++counts[1];
                counts[2] += transition.left.size() + transition.right.size();
            }
        }
    }
    return counts;
}

void write_size(const Size& value) {
    std::cout << '[' << value[0] << ',' << value[1] << ',' << value[2] << ']';
}

u64 integer() {
    u64 value;
    if (!(std::cin >> value)) throw std::runtime_error("missing integer in runtime instructions");
    return value;
}

std::string token() {
    std::string value;
    if (!(std::cin >> value)) throw std::runtime_error("missing token in runtime instructions");
    return value;
}

std::vector<State> ids() {
    std::vector<State> values(integer());
    for (auto& value : values) value = integer();
    return values;
}

Linear_Form read_form(u64 states) {
    Linear_Form form;
    auto count = integer();
    for (u64 i = 0; i < count; ++i) {
        auto destination = integer();
        if (destination >= states) throw std::runtime_error("unknown successor state");
        Coefficient coefficient;
        for (mpz_ptr part : {coefficient.a, coefficient.b, coefficient.c, coefficient.d, coefficient.k}) {
            if (mpz_set_str(part, token().c_str(), 10)) throw std::runtime_error("invalid exact coefficient");
        }
        if (mpz_sgn(coefficient.k) < 0 || !mpz_fits_slong_p(coefficient.k)) {
            throw std::runtime_error("invalid coefficient exponent");
        }
        form.components.emplace_back(coefficient, destination);
    }
    return form;
}

WTT read_wtt() {
    auto states = integer();
    auto symbols = integer();
    auto root = integer();
    auto leaves = ids();
    WTT::Transitions transitions(states, std::vector<WTT::Transition>(symbols));
    auto rows = integer();
    for (u64 i = 0; i < rows; ++i) {
        auto source = integer();
        auto symbol = integer();
        auto ll = read_form(states);
        auto lr = read_form(states);
        auto rl = read_form(states);
        auto rr = read_form(states);
        transitions.at(source).at(symbol) = WTT::Transition(ll, lr, rl, rr);
    }
    return WTT(transitions, leaves, {root});
}

SWTA read_swta() {
    auto states = integer();
    auto symbols = integer();
    auto colors = integer();
    auto root = integer();
    auto leaves = ids();
    SWTA::Transition_Builder builder({symbols, colors});
    auto rows = integer();
    for (u64 i = 0; i < rows; ++i) {
        auto source = integer();
        auto symbol = integer();
        auto color = integer();
        auto left = read_form(states);
        auto right = read_form(states);
        builder.add_transition(source, symbol, color, SWTA::Transition(left, right));
    }
    return SWTA(builder.build(states), {root}, leaves);
}

SWTA lift_wire_symbol(const SWTA& input, u64 symbols) {
    if (input.number_of_internal_symbols() != 1 || symbols == 0) {
        throw std::runtime_error("lift requires a one-symbol SWTA and a nonempty alphabet");
    }
    auto transitions = input.transitions;
    for (auto& row : transitions) {
        const auto rules = row.at(0);
        row.resize(symbols, rules);
    }
    return SWTA(transitions, input.initial_states, input.states_with_leaf_transitions);
}

bool has_terminal_leaves(const WTT& first) {
    if (first.states_with_leaf_transitions.get_bit_value(first.initial_states.at(0))) return false;
    for (State q : first.states_with_leaf_transitions.into_vector()) {
        for (const auto& transition : first.transitions[q]) {
            if (transition.is_present()) return false;
        }
    }
    return true;
}

void write_form(const Linear_Form& form) {
    std::cout << '[';
    bool first = true;
    for (const auto& [coef, target] : form.components) {
        if (!first) std::cout << ',';
        first = false;
        std::cout << '[' << target << ",[" << coefficient_key(coef) << "]]";
    }
    std::cout << ']';
}

void dump(const SWTA& value) {
    std::cout << "{\"states\":" << value.number_of_states() << ",\"symbols\":"
              << value.number_of_internal_symbols() << ",\"colors\":" << value.number_of_colors()
              << ",\"root\":" << value.initial_states.at(0) << ",\"leaves\":[";
    bool first = true;
    for (State q : value.states_with_leaf_transitions.into_vector()) {
        if (!first) std::cout << ',';
        first = false;
        std::cout << q;
    }
    std::cout << "],\"rules\":[";
    first = true;
    for (State q = 0; q < value.number_of_states(); ++q) {
        for (Internal_Symbol s = 0; s < value.number_of_internal_symbols(); ++s) {
            for (Color c = 0; c < value.number_of_colors(); ++c) {
                const auto& t = value.transitions[q][s][c];
                if (!t.is_present()) continue;
                if (!first) std::cout << ',';
                first = false;
                std::cout << '[' << q << ',' << s << ',' << c << ',';
                write_form(t.left);
                std::cout << ',';
                write_form(t.right);
                std::cout << ']';
            }
        }
    }
    std::cout << "]}\n";
}

void sweep(std::vector<WTT>& operators) {
    auto box = integer();
    auto step = integer();
    auto stop = integer();
    auto backwards = integer();
    auto inputs = ids();
    operators.push_back(perform_staircase_construction(operators.at(box), inputs, step, stop,
        backwards ? RIGHT_LEFT : LEFT_RIGHT));
}

int main() {
    try {
        std::vector<WTT> operators;
        std::vector<SWTA> automata;
        std::string op;
        while (std::cin >> op) {
            if (op == "wtt") operators.push_back(read_wtt());
            else if (op == "swta") automata.push_back(read_swta());
            else if (op == "preset_wtt") {
                auto name = static_cast<Predefined_WTT_Names>(integer());
                operators.push_back(get_predefined_wtt(name, {integer(), 1}));
            } else if (op == "preset_swta") {
                automata.push_back(get_predefined_swta(static_cast<Predefined_SWTA_Names>(integer())));
            } else if (op == "lift") {
                const auto& input = automata.at(integer());
                automata.push_back(lift_wire_symbol(input, integer()));
            } else if (op == "then" || op == "append") {
                auto& first = operators.at(integer());
                auto& second = operators.at(integer());
                if (first.number_of_internal_symbols() != second.number_of_internal_symbols()) {
                    throw std::runtime_error("operator alphabets differ");
                }
                if (op == "then") {
                    operators.push_back(compose_wtts_sequentially(first, second));
                } else {
                    if (!has_terminal_leaves(first)) throw std::runtime_error("append requires terminal-only leaves");
                    operators.push_back(compose_wtts_horizontally(first, second));
                }
            } else if (op == "sweep") sweep(operators);
            else if (op == "apply") {
                const auto& input = automata.at(integer());
                auto& tt = operators.at(integer());
                bool shrink = integer();
                if (input.number_of_internal_symbols() != tt.number_of_internal_symbols()) {
                    throw std::runtime_error("SWTA and operator alphabets differ");
                }
                auto result = apply_wtt_to_swta(input, tt);
                auto raw = measure(result);
                if (shrink) result = compact(result);
                std::cout << "{\"product\":";
                write_size(raw);
                std::cout << ",\"output\":";
                write_size(measure(result));
                std::cout << "}\n";
                automata.push_back(std::move(result));
            } else if (op == "equiv" || op == "same_domain") {
                const auto& a = automata.at(integer());
                const auto& b = automata.at(integer());
                if (a.number_of_internal_symbols() != b.number_of_internal_symbols() ||
                    a.number_of_colors() != b.number_of_colors()) {
                    throw std::runtime_error("verification alphabets differ");
                }
                const auto equal = op == "equiv" ? equivalence::equal(a, b)
                    : equivalence::compare_domains(a, b).has_value();
                std::cout << "{\"equivalent\":" << (equal ? "true" : "false") << "}\n";
            } else if (op == "size") {
                std::cout << "{\"size\":";
                write_size(measure(automata.at(integer())));
                std::cout << "}\n";
            } else if (op == "dump") dump(automata.at(integer()));
            else throw std::runtime_error("unknown runtime instruction: " + op);
        }
    } catch (const std::exception& error) {
        std::cerr << "qflow: " << error.what() << '\n';
        return 1;
    }
}
