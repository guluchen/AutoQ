#include "autoq/ancilla.hh"
#include "autoq/ancilla_reorder.hh"
#include "autoq/error.hh"
#include "autoq/util/string.hh"
#include "autoq/weighted.hh"

#include <algorithm>
#include <charconv>
#include <fstream>
#include <iomanip>
#include <initializer_list>
#include <iterator>
#include <limits>
#include <map>
#include <regex>
#include <sstream>
#include <span>
#include <string_view>

namespace AUTOQ {
namespace {

const std::regex wire_reference(R"(([A-Za-z_]\w*)\s*\[\s*([0-9]+)\s*\])");

int read_index(std::string_view text, const char* purpose) {
    int value;
    const auto end = text.data() + text.size();
    const auto [last, error] = std::from_chars(text.data(), end, value);
    if (error != std::errc{} || last != end || value < 0)
        THROW_AUTOQ_ERROR(std::string("Invalid ") + purpose + " \"" + std::string(text) + "\".");
    return value;
}

struct Register {
    int start;
    int size;
};

struct Circuit {
    int width = 0;
    std::map<std::string, Register> registers;
    std::string body;

    int wire(const std::smatch& reference) const {
        const auto reg = registers.find(reference[1].str());
        if (reg == registers.end())
            THROW_AUTOQ_ERROR("Unknown quantum register in \"" + reference.str() + "\".");
        const int offset = read_index(reference[2].str(), "qubit index");
        if (offset >= reg->second.size)
            THROW_AUTOQ_ERROR("Qubit \"" + reference.str() + "\" is outside its register.");
        return reg->second.start + offset;
    }

    int wire(const std::string& selection) const {
        const auto label = String::trim(selection);
        std::smatch reference;
        if (std::regex_match(label, reference, wire_reference))
            return wire(reference);
        const int index = read_index(label, "ancilla qubit index");
        if (index >= width)
            THROW_AUTOQ_ERROR("Ancilla qubit " + label + " is outside the circuit.");
        return index;
    }
};

Circuit read_circuit(const std::string& filename) {
    if (!weighted_circuit_supported(filename))
        THROW_AUTOQ_ERROR("Ancilla checks require a unitary circuit using supported gates and manual loops.");
    std::ifstream input(filename);
    if (!input)
        THROW_AUTOQ_ERROR("Unable to open file \"" + filename + "\".");

    static const std::regex declaration(
        R"((?:qreg\s+([A-Za-z_]\w*)\s*\[\s*([0-9]+)\s*\]|qubit\s*\[\s*([0-9]+)\s*\]\s*([A-Za-z_]\w*))\s*;)");
    static const std::regex header(R"((?:OPENQASM|include|bit\b|creg\b)[^;]*;)");
    Circuit circuit;
    std::ostringstream body;
    auto append_statement = [&](const std::string& statement) {
        if (statement.starts_with("STOP"))
            THROW_AUTOQ_ERROR("Remove STOP to check the entire circuit for ancilla safety.");
        if (statement == AncillaShift::forward || statement == AncillaShift::backward)
            THROW_AUTOQ_ERROR("The input circuit cannot use internal ancilla shift operations.");
        if (std::regex_match(statement, header))
            return;
        std::smatch reg;
        if (std::regex_match(statement, reg, declaration)) {
            const auto name = reg[1].matched ? reg[1].str() : reg[4].str();
            const int size = read_index(reg[2].matched ? reg[2].str() : reg[3].str(),
                                        "quantum register size");
            if (size == 0 || size > std::numeric_limits<int>::max() - circuit.width)
                THROW_AUTOQ_ERROR("Invalid total width for quantum register \"" + name + "\".");
            if (!circuit.registers.emplace(name, Register{circuit.width, size}).second)
                THROW_AUTOQ_ERROR("Duplicate quantum register \"" + name + "\".");
            circuit.width += size;
            return;
        }
        // Flatten the register references while preserving gate parameters and for loops.
        std::size_t end = 0;
        for (std::sregex_iterator it(statement.begin(), statement.end(), wire_reference), last; it != last; ++it) {
            body << statement.substr(end, it->position() - end) << "q[" << circuit.wire(*it) << ']';
            end = it->position() + it->length();
        }
        body << statement.substr(end) << '\n';
    };

    bool in_gate_definition = false;
    std::string line;
    while (std::getline(input, line)) {
        line = String::strip_line_comment(line);
        // As in the regular executor, gate calls are dispatched to built-ins.
        if (in_gate_definition || line.starts_with("gate ")) {
            const auto close = line.find('}');
            in_gate_definition = close == std::string::npos;
            if (in_gate_definition)
                continue;
            line = String::trim(line.substr(close + 1));
        }
        for (std::size_t start = 0; start < line.size();) {
            const auto semicolon = line.find(';', start);
            const auto length = semicolon == std::string::npos ? semicolon : semicolon + 1 - start;
            append_statement(String::trim(line.substr(start, length)));
            if (semicolon == std::string::npos)
                break;
            start = semicolon + 1;
        }
    }
    if (circuit.width == 0)
        THROW_AUTOQ_ERROR("No quantum register declared in \"" + filename + "\".");
    if (in_gate_definition)
        THROW_AUTOQ_ERROR("Unclosed QASM gate definition.");
    circuit.body = std::move(body).str();
    return circuit;
}

std::string gate(const char* name, std::initializer_list<int> wires) {
    std::string line = name;
    const char* separator = " ";
    for (int wire : wires) {
        line += separator;
        line += "q[" + std::to_string(wire) + ']';
        separator = ", ";
    }
    return line + ";\n";
}

// Implement a multi-controlled X with borrowed wires. The two passes cancel
// their dependence on the original borrowed bits and restore all of them.
void append_controlled_x(std::vector<std::string>& gates, std::span<const int> controls,
                         int target, std::span<const int> borrowed) {
    if (controls.size() == 2) {
        gates.push_back(gate("ccx", {controls[0], controls[1], target}));
        return;
    }
    const auto scratch = borrowed.first(controls.size() - 2);
    std::vector<std::string> chain{gate("ccx", {controls[0], controls[1], scratch[0]})};
    for (std::size_t i = 1; i < scratch.size(); ++i)
        chain.push_back(gate("ccx", {controls[i + 1], scratch[i - 1], scratch[i]}));
    const auto toggle = gate("ccx", {controls.back(), scratch.back(), target});
    gates.insert(gates.end(), chain.begin(), chain.end());
    gates.push_back(toggle);
    gates.insert(gates.end(), chain.rbegin(), chain.rend());
    gates.insert(gates.end(), chain.begin() + 1, chain.end());
    gates.push_back(toggle);
    gates.insert(gates.end(), chain.rbegin(), chain.rend() - 1);
}

std::vector<std::string> selector_gates(int first, int second, const std::vector<int>& dirty,
                                        const std::vector<int>& borrowed) {
    std::vector<std::string> gates{gate("h", {first}), gate("h", {second})};
    // Selector 01 reflects the all-zero dirty basis state.
    gates.push_back(gate("x", {first}));
    for (int wire : dirty)
        gates.push_back(gate("x", {wire}));
    gates.push_back(gate("h", {dirty.back()}));
    std::vector<int> controls{first, second};
    controls.insert(controls.end(), dirty.begin(), dirty.end() - 1);
    append_controlled_x(gates, controls, dirty.back(), borrowed);
    gates.push_back(gate("h", {dirty.back()}));
    for (int wire : dirty)
        gates.push_back(gate("x", {wire}));
    gates.push_back(gate("x", {first}));
    return gates;
}

// Shift decomposition: selector 10 increments the dirty register, MSB first.
std::vector<std::string> shift_gates(int first, int second, const std::vector<int>& dirty,
                                     const std::vector<int>& borrowed) {
    std::vector<std::string> gates{gate("x", {second})};
    std::vector<int> controls{first, second};
    for (std::size_t i = 0; i < dirty.size(); ++i) {
        controls.resize(2);
        controls.insert(controls.end(), dirty.begin() + i + 1, dirty.end());
        append_controlled_x(gates, controls, dirty[i], borrowed);
    }
    gates.push_back(gate("x", {second}));
    return gates;
}

std::pair<std::vector<bool>, std::vector<int>> read_selections(
    const Circuit& circuit, const std::vector<std::string>& clean,
    const std::vector<std::string>& dirty) {
    std::vector<bool> fixed_zero(circuit.width);
    for (const auto& label : clean) {
        const int wire = circuit.wire(label);
        if (fixed_zero[wire])
            THROW_AUTOQ_ERROR("Duplicate clean qubit \"" + label + "\".");
        fixed_zero[wire] = true;
    }
    std::vector<int> dirty_wires;
    std::vector<bool> is_dirty(circuit.width);
    for (const auto& label : dirty) {
        const int wire = circuit.wire(label);
        if (fixed_zero[wire] || is_dirty[wire])
            THROW_AUTOQ_ERROR("Dirty qubit \"" + label + "\" is listed more than once or is also clean.");
        dirty_wires.push_back(wire);
        is_dirty[wire] = true;
    }
    return {std::move(fixed_zero), std::move(dirty_wires)};
}
} // namespace

AncillaCheck make_ancilla_check(const std::string& filename,
                               const std::vector<std::string>& clean,
                               const std::vector<std::string>& dirty, DirtyShift shift_mode) {
    if (clean.empty() && dirty.empty())
        THROW_AUTOQ_ERROR("Specify at least one qubit with --clean or --dirty.");
    const auto circuit = read_circuit(filename);
    auto [fixed_zero, dirty_wires] = read_selections(circuit, clean, dirty);

    AncillaCheck check{"", {}, circuit.width};
    std::vector<std::string> wrapper;
    if (!dirty_wires.empty()) {
        std::vector<bool> is_dirty(circuit.width);
        for (int wire : dirty_wires)
            is_dirty[wire] = true;
        const auto scratch_count = dirty_wires.size() - 1;
        std::vector<int> borrowed;
        for (int wire = 0; wire < circuit.width && borrowed.size() < scratch_count; ++wire)
            if (!is_dirty[wire])
                borrowed.push_back(wire);
        const auto extra = 2 + scratch_count - borrowed.size();
        if (extra > static_cast<std::size_t>(std::numeric_limits<int>::max() - circuit.width))
            THROW_AUTOQ_ERROR("The ancilla check circuit is too wide.");
        fixed_zero.resize(circuit.width + extra, true);
        for (std::size_t wire = static_cast<std::size_t>(circuit.width) + 2;
             wire < fixed_zero.size(); ++wire)
            borrowed.push_back(static_cast<int>(wire));
        const int first = circuit.width, second = circuit.width + 1;
        wrapper = selector_gates(first, second, dirty_wires, borrowed);
        auto decomposition = shift_mode == DirtyShift::Direct
            ? std::vector<std::string>{} : shift_gates(first, second, dirty_wires, borrowed);
        if (shift_mode == DirtyShift::LegacyGates) {
            std::move(decomposition.begin(), decomposition.end(), std::back_inserter(wrapper));
        } else {
            // Give the selectors the first two levels. Keep the existing data
            // slots and fill the dirty slots in LSB-to-MSB order.
            check.wire_to_level.resize(fixed_zero.size());
            check.wire_to_level[first] = 0;
            check.wire_to_level[second] = 1;
            int level = 2;
            auto next_dirty = dirty_wires.rbegin();
            std::vector<bool> level_fixed_zero(fixed_zero.size());
            level_fixed_zero[0] = level_fixed_zero[1] = true;
            for (int wire = 0; wire < static_cast<int>(fixed_zero.size()); ++wire) {
                if (wire == first || wire == second)
                    continue;
                const int selected = wire < circuit.width && is_dirty[wire] ? *next_dirty++ : wire;
                check.wire_to_level[selected] = level;
                level_fixed_zero[level++] = fixed_zero[selected];
            }
            fixed_zero = std::move(level_fixed_zero);
            check.shift.emplace(AncillaShift{first, second, std::move(dirty_wires), std::move(decomposition)});
        }
    }

    std::ostringstream wrapped;
    wrapped << "OPENQASM 2.0;\nqreg q[" << fixed_zero.size() << "];\n";
    for (const auto& gate : wrapper)
        wrapped << gate;
    if (check.shift)
        wrapped << AncillaShift::forward << '\n';
    wrapped << circuit.body;
    if (check.shift)
        wrapped << AncillaShift::backward << '\n';
    // Undo the remaining wrapper gates after the inverse shift.
    for (auto gate = wrapper.rbegin(); gate != wrapper.rend(); ++gate)
        wrapped << *gate;
    check.circuit = std::move(wrapped).str();
    check.fixed_zero = std::move(fixed_zero);
    return check;
}

void for_each_dirty_check(const std::string& filename, const std::vector<std::string>& clean,
                          const std::vector<std::string>& dirty,
                          const std::function<void(AncillaCheck, const std::string&, bool)>& visit) {
    if (dirty.empty())
        THROW_AUTOQ_ERROR("--dirty-method 2m requires at least one --dirty qubit.");
    const auto circuit = read_circuit(filename);
    auto [fixed_zero, dirty_wires] = read_selections(circuit, clean, dirty);
    const auto header = "OPENQASM 2.0;\nqreg q[" + std::to_string(circuit.width) + "];\n";
    for (std::size_t i = 0; i < dirty_wires.size(); ++i) {
        const int wire = dirty_wires[i];
        fixed_zero[wire] = true;
        visit({header + circuit.body, fixed_zero, circuit.width}, dirty[i], false);
        const auto h = gate("h", {wire});
        visit({header + h + circuit.body + h, fixed_zero, circuit.width}, dirty[i], true);
        fixed_zero[wire] = false;
    }
}

void write_2m_specification_pack(std::ostream& output, const std::string& filename,
                                 const std::vector<std::string>& clean,
                                 const std::vector<std::string>& dirty, bool no_reorder) {
    if (dirty.empty()) THROW_AUTOQ_ERROR("The 2m specification pack requires at least one dirty qubit.");
    const auto circuit = read_circuit(filename);
    const auto [fixed_zero, dirty_wires] = read_selections(circuit, clean, dirty);
    std::vector<int> clean_wires;
    for (int wire = 0; wire < circuit.width; ++wire)
        if (fixed_zero[wire]) clean_wires.push_back(wire);
    std::istringstream qasm("OPENQASM 2.0;\nqreg q[" + std::to_string(circuit.width) + "];\n" + circuit.body);
    output << "{\"format\":\"autoq-product-swta-pack-v1\",\"qubits\":" << circuit.width
           << ",\"check_count\":" << 2 * dirty_wires.size() << ",\"basis\":[\"Z\",\"X\"],\"root\":0}\n";
    for_each_2m_order(qasm, fixed_zero, dirty_wires, no_reorder,
        [&](std::size_t index, const std::vector<int>& mapping) {
            auto level = [&](int wire) { return mapping.empty() ? wire : mapping[wire]; };
            auto fixed = clean_wires;
            fixed.push_back(dirty_wires[index]);
            for (auto& wire : fixed) wire = level(wire);
            std::sort(fixed.begin(), fixed.end());
            output << "{\"target\":" << std::quoted(dirty[index]) << ",\"target_wire\":" << dirty_wires[index]
                   << ",\"checks\":[" << 2 * index + 1 << ',' << 2 * index + 2 << "],\"fixed_zero_levels\":[";
            for (std::size_t i = 0; i < fixed.size(); ++i) {
                if (i) output << ',';
                output << fixed[i];
            }
            output << "],\"wire_to_level_runs\":[";
            for (std::size_t i = 0; i < mapping.size();) {
                const auto first = i;
                const int step = i + 1 < mapping.size() ? mapping[i + 1] - mapping[i] : 0;
                while (++i < mapping.size() && mapping[i] - mapping[i - 1] == step) {}
                if (first) output << ',';
                output << '[' << mapping[first] << ',' << step << ',' << i - first << ']';
            }
            output << "]}\n";
        });
    if (!output) THROW_AUTOQ_ERROR("Failed to write the compact 2m SWTA specification pack.");
}

std::pair<AncillaCheck, AncillaCheck> make_register_dirty_checks(
    const std::string& filename, const std::vector<std::string>& clean,
    const std::vector<std::string>& dirty) {
    if (dirty.empty())
        THROW_AUTOQ_ERROR("--dirty-method two requires at least one --dirty qubit.");
    const auto circuit = read_circuit(filename);
    auto [fixed_zero, dirty_wires] = read_selections(circuit, clean, dirty);
    const auto header = "OPENQASM 2.0;\nqreg q[" + std::to_string(circuit.width) + "];\n";
    AncillaCheck basis{header + circuit.body, fixed_zero, circuit.width};
    basis.preserve_basis.resize(circuit.width);
    std::string hadamards;
    for (int wire : dirty_wires) {
        basis.preserve_basis[wire] = true;
        fixed_zero[wire] = true;
        hadamards += gate("h", {wire});
    }
    AncillaCheck plus{header + hadamards + circuit.body + hadamards,
                      std::move(fixed_zero), circuit.width};
    return {std::move(basis), std::move(plus)};
}

AncillaCheck make_selector_dirty_check(const std::string& filename,
                                       const std::vector<std::string>& clean,
                                       const std::vector<std::string>& dirty) {
    if (dirty.empty())
        THROW_AUTOQ_ERROR("--dirty-method two-selector requires at least one --dirty qubit.");
    const auto circuit = read_circuit(filename);
    auto [fixed_zero, dirty_wires] = read_selections(circuit, clean, dirty);
    if (circuit.width == std::numeric_limits<int>::max())
        THROW_AUTOQ_ERROR("The ancilla check circuit is too wide.");

    const int selector = circuit.width;
    const int width = circuit.width + 1;
    AncillaCheck check{"", std::vector<bool>(width), circuit.width};
    check.basis_selector = selector;
    check.wire_to_level.resize(width);
    check.wire_to_level[selector] = 0;
    check.fixed_zero[0] = true; // Temporary product specification for reordering.
    check.preserve_basis.resize(width);
    for (int wire = 0; wire < circuit.width; ++wire) {
        check.wire_to_level[wire] = wire + 1;
        check.fixed_zero[wire + 1] = fixed_zero[wire];
    }

    std::string hadamards;
    for (int wire : dirty_wires) {
        check.preserve_basis[wire + 1] = true;
        hadamards += gate("ch", {selector, wire});
    }
    check.circuit = "OPENQASM 2.0;\nqreg q[" + std::to_string(width) + "];\n"
        + hadamards + circuit.body + hadamards;
    return check;
}

AncillaRegisterCheck make_ancilla_register_check(const std::string& filename,
                                                const std::string& register_name) {
    const auto circuit = read_circuit(filename);
    const auto entry = circuit.registers.find(register_name);
    if (entry == circuit.registers.end())
        THROW_AUTOQ_ERROR("Unknown quantum register \"" + register_name + "\".");
    const auto [start, size] = entry->second;
    if (size > std::numeric_limits<int>::max() - circuit.width)
        THROW_AUTOQ_ERROR("The register check circuit is too wide.");
    const int width = circuit.width + size;

    AncillaRegisterCheck check;
    check.fixed_zero.resize(width);
    check.wire_to_level.resize(width);
    int level = 0;
    for (int wire = 0; wire < circuit.width; ++wire) {
        check.wire_to_level[wire] = level++;
        if (wire < start || wire >= start + size)
            continue;
        const int reference = circuit.width + wire - start;
        check.wire_to_level[reference] = level++;
        // Keep each Bell pair adjacent in the automata order.
        const auto target_level = check.wire_to_level[wire];
        const auto reference_level = check.wire_to_level[reference];
        check.fixed_zero[target_level] = check.fixed_zero[reference_level] = true;
        check.pairs.emplace_back(target_level, reference_level);
    }

    std::ostringstream wrapped;
    wrapped << "OPENQASM 2.0;\nqreg q[" << width << "];\n";
    for (int i = 0; i < size; ++i)
        wrapped << gate("h", {start + i}) << gate("cx", {start + i, circuit.width + i});
    wrapped << circuit.body;
    for (int i = 0; i < size; ++i)
        wrapped << gate("cx", {start + i, circuit.width + i}) << gate("h", {start + i});
    check.circuit = std::move(wrapped).str();
    return check;
}
} // namespace AUTOQ
