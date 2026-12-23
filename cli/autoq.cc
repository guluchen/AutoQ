#include <fstream>
#include <filesystem>
#include <sstream>
#include <iostream>
#include "autoq/error.hh"
#include "autoq/error_messages.hh"
#include "autoq/ancilla.hh"
#include "autoq/ancilla_reorder.hh"
#include "autoq/color_packing.hh"
#include "autoq/weighted.hh"
#include "autoq/parsing/parser/timbuk_parser.hh"
#include "autoq/serialization/timbuk_serializer.hh"
#include "autoq/aut_description.hh"
#include "autoq/inclusion.hh"
#include "autoq/util/types.hh"
#include "autoq/util/util.hh"
#include "autoq/util/string.hh"
#include "autoq/parsing/ExtendedDirac/EvaluationVisitor.h"
#include "autoq/util/qasm_n_tuple.hh"
#include "autoq/complex/complex.hh"
#include <sys/wait.h>
#include <unistd.h>
#include <chrono>
#include <cctype>
#include <cstring>
#include <iomanip>
#include <regex>
#include <type_traits>
#include <fenv.h>
#ifdef __APPLE__
#include <fenv_darwin.h>
#endif
#include <CLI11.hpp>
#include <version.h>

using namespace std;

constexpr int kExtractQubitError = -1;

int extract_qubit(const std::string& filename) {
    std::ifstream file(filename);
    if (!file.is_open()) {
        AUTOQ::Util::Log::error("Unable to open file");
        return kExtractQubitError;
    }

    std::string line;
    // OpenQASM 2 writes "qreg name[N];". OpenQASM 3 writes "qubit[N] name;" (#46).
    std::regex pattern(R"((?:qreg\s+\w+\s*\[\s*(\d+)\s*\]|qubit\s*\[\s*(\d+)\s*\]\s*\w+)\s*;)");
    std::smatch match;
    while (std::getline(file, line)) {
        if (std::regex_search(line, match, pattern)) {
            try {
                return std::stoi(match[1].matched ? match[1].str() : match[2].str());
            } catch (const std::out_of_range&) {
                THROW_AUTOQ_ERROR("The qubit count in \"" + line + "\" is too large.");
            }
        }
    }

    AUTOQ::Util::Log::error("Pattern not found");
    return kExtractQubitError;
}

namespace {
constexpr size_t kBytesPerMB = 1024 * 1024;

// CLI option names (placeholder names in help)
const char* kOptPreHsl = "pre.hsl";
const char* kOptCircuitQasm = "circuit.qasm";
const char* kOptPostHsl = "post.hsl";
const char* kOptCircuit1Qasm = "circuit1.qasm";
const char* kOptCircuit2Qasm = "circuit2.qasm";
const char* kOptStatesHsl = "states.hsl";

// CLI option description strings (reused across subcommands)
const char* kPreFileOpt = "the precondition file";
const char* kPostFileOpt = "the postcondition file";
const char* kStatesFileOpt = "the automaton file";
const char* kCircuitFileOpt = "the OpenQASM 2.0 or 3.0 circuit file";
const char* kLoopsumOpt = "Summarize loops using symbolic execution.";
const char* kLatexOpt = "Print the statistics for tables in LaTeX.";

// Parameter key and values for loop execution mode
const char* kParamLoop = "loop";
const char* kLoopManual = "manual";
const char* kLoopSymbolic = "symbolic";

// Number of elements to remove from autVec after ReadTwoAutomata (pre+circuit or aut+spec)
constexpr size_t kAutVecEraseCount = 2;
constexpr const char* kWeightedOption = "swta";
constexpr const char* kWeightedInclusionOption = "swta-inclusion";
constexpr const char* kReorderAncillaOption = "reorder";
constexpr const char* kDumpSwtaOption = "dump-swta";

namespace EM = AUTOQ::ErrorMessages;

const char* kOutputLabel = "OUTPUT:\n";

void print_verification_result(int qubitNum, int gateCount, bool verify,
                               const chrono::steady_clock::time_point& start) {
    std::ostringstream oss;
    oss << "The quantum program has [" << qubitNum << "] qubits and ["
        << gateCount << "] gates. The verification process ["
        << (verify ? "OK" : "failed") << "] in ["
        << AUTOQ::Util::Convert::ToString(chrono::steady_clock::now() - start)
        << "] with [" << (AUTOQ::Util::getPeakRSS() / kBytesPerMB) << "MB] memory usage.";
    AUTOQ::Util::Log::info(oss.str());
}

void print_loop_invariant_result(bool verify) {
    AUTOQ::Util::Log::info(verify ? "[OK] The circuit execution satisfies the loop invariant."
                                  : "[ERROR] The circuit execution violates the loop invariant.");
}

bool is_word_at(const std::string& s, size_t i, const char* word) {
    if (i > 0) {
        const unsigned char prev = static_cast<unsigned char>(s[i - 1]);
        if (std::isalnum(prev) || prev == '_')
            return false;
    }
    const size_t n = std::strlen(word);
    if (s.compare(i, n, word) != 0)
        return false;
    if (i + n < s.size()) {
        const unsigned char c = static_cast<unsigned char>(s[i + n]);
        if (std::isalnum(c) || c == '_')
            return false;
    }
    return true;
}

// First if/while on one line, ignoring // comments. eq does not run either.
const char* control_flow_on_line(const std::string& line) {
    const char* found = nullptr;
    size_t at = std::string::npos;
    for (const char* word : {"if", "while"}) {
        for (size_t i = 0; i < line.size(); ++i) {
            if (i < at && is_word_at(line, i, word)) {
                found = word;
                at = i;
                break;
            }
        }
    }
    return found;
}

const char* circuit_control_flow(const std::string& filename) {
    std::ifstream file(filename);
    if (!file.is_open())
        THROW_AUTOQ_ERROR(std::string(EM::kOpenFilePrefix) + filename + ".");
    std::string line;
    while (std::getline(file, line)) {
        if (const char* word = control_flow_on_line(AUTOQ::String::strip_line_comment(line)))
            return word;
    }
    return nullptr;
}

void reject_eq_control_flow(const std::string& filename) {
    const char* word = circuit_control_flow(filename);
    if (word == nullptr)
        return;
    const std::string what = std::string(word) == "if" ? "if statements" : "while loops";
    THROW_AUTOQ_ERROR(what + " are not supported by eq: \"" + filename + "\".");
}

void print_equivalence_result(bool result,
                               const chrono::steady_clock::time_point& start) {
    std::ostringstream oss;
    oss << "The two quantum programs are verified to be ["
        << (result ? "equal" : "unequal") << "] in ["
        << AUTOQ::Util::Convert::ToString(chrono::steady_clock::now() - start)
        << "] with [" << (AUTOQ::Util::getPeakRSS() / kBytesPerMB) << "MB] memory usage.";
    AUTOQ::Util::Log::info(oss.str());
}
}  // namespace

using AUTOQ::adjust_N_in_nTuple;
using AUTOQ::InclusionMode;
using AUTOQ::Parsing::AutomatonRole;

template<typename Symbol>
static void run_execution_impl(const std::string& pre, const std::string& circuit,
                               const ParameterMap& params) {
    auto [autVec, qp] = AUTOQ::Parsing::TimbukParser<Symbol>::ReadTwoAutomata(pre, pre, circuit);
    auto aut = autVec.at(0);
    autVec.erase(autVec.begin(), autVec.begin() + kAutVecEraseCount);
    bool verify = aut.execute(circuit, qp, autVec, params);
    if (!autVec.empty()) print_loop_invariant_result(verify);
    aut.print_language(kOutputLabel);
}

static void run_execution(const std::string& pre, const std::string& circuit,
                          const ParameterMap& params) {
    auto aut1 = ReadAutomaton(pre);
    if (std::holds_alternative<AUTOQ::PredicateAutomata>(aut1)) {
        THROW_AUTOQ_ERROR(EM::kPredicatePrecondition);
    }
    if (std::holds_alternative<AUTOQ::SymbolicAutomata>(aut1) || AUTOQ::SymbolicAutomata::check_the_invariants_types(circuit) == "Symbolic")
        run_execution_impl<AUTOQ::Symbol::Symbolic>(pre, circuit, params);
    else
        run_execution_impl<AUTOQ::Symbol::Concrete>(pre, circuit, params);
}

static void run_equivalence(const std::string& circuit1, const std::string& circuit2,
                           const ParameterMap& params, bool latex,
                           const chrono::steady_clock::time_point& start) {
    int n1 = extract_qubit(circuit1);
    if (n1 == kExtractQubitError)
        THROW_AUTOQ_ERROR("Cannot extract qubit count from circuit: " + circuit1);
    int n2 = extract_qubit(circuit2);
    if (n2 == kExtractQubitError)
        THROW_AUTOQ_ERROR("Cannot extract qubit count from circuit: " + circuit2);
    reject_eq_control_flow(circuit1);
    reject_eq_control_flow(circuit2);
    AUTOQ::ConcreteAutomata aut = AUTOQ::ConcreteAutomata::prefix_basis(n1);
    AUTOQ::ConcreteAutomata aut2 = AUTOQ::ConcreteAutomata::prefix_basis(n2);
    aut.execute(circuit1, {}, {}, params);
    aut2.execute(circuit2, {}, {}, params);
    bool result = aut <<= aut2;
    if (latex) {
        // (latex stats output commented out)
    } else {
        print_equivalence_result(result, start);
    }
}

// Use one directory per entailment, so a multi-check verification never
// overwrites another obligation's specifications.
static void dump_swta_specifications(const std::string& directory, std::size_t check_index,
                                     const AUTOQ::ConcreteAutomata& pre, const AUTOQ::ConcreteAutomata& post,
                                     const std::vector<int>& wire_to_level, int original_width,
                                     const std::string& basis, const std::string& target) {
    namespace fs = std::filesystem;
    const fs::path root(directory);
    fs::create_directories(root);
    const auto folder = root / ("check-" + std::to_string(check_index));
    if (!fs::create_directory(folder))
        THROW_AUTOQ_ERROR("SWTA dump directory already exists: " + folder.string());
    std::ofstream pre_file(folder / "pre.swta.json");
    std::ofstream post_file(folder / "post.swta.json");
    AUTOQ::WeightedAutomata::write_specification(pre_file, pre, false);
    AUTOQ::WeightedAutomata::write_specification(post_file, post, true);
    pre_file.close();
    post_file.close();
    if (!pre_file || !post_file)
        THROW_AUTOQ_ERROR("Failed to finish writing the SWTA specifications in " + folder.string());
    std::ofstream meta(folder / "check.json");
    meta << "{\n  \"basis\": " << std::quoted(basis) << ",\n  \"target\": " << std::quoted(target)
         << ",\n  \"original_qubits\": " << original_width << ",\n  \"wire_to_level\": [";
    for (std::size_t i = 0; i < wire_to_level.size(); ++i) {
        if (i) meta << ", ";
        meta << wire_to_level[i];
    }
    meta << "]\n}\n";
    meta.close();
    if (!meta) THROW_AUTOQ_ERROR("Failed to write SWTA check metadata in " + folder.string());
}

template<typename Symbol>
static void run_verification_impl(const std::string& pre, const std::string& post, const std::string& circuit,
                                  const ParameterMap& params, bool latex, InclusionMode mode,
                                  const chrono::steady_clock::time_point& start) {
    const auto parse_start = std::chrono::steady_clock::now();
    auto [autVec, qp] = AUTOQ::Parsing::TimbukParser<Symbol>::ReadTwoAutomata(pre, post, circuit, AutomatonRole::Postcondition);
    auto aut = autVec.at(0);
    auto spec = autVec.at(1);
    autVec.erase(autVec.begin(), autVec.begin() + kAutVecEraseCount);
    if (const auto reorder = params.find(kReorderAncillaOption); reorder != params.end()) {
        const bool required = reorder->second == "required";
        if constexpr (std::is_same_v<Symbol, AUTOQ::Symbol::Concrete>) {
            if (autVec.empty()) {
                if (auto spans = AUTOQ::reorder_ancilla_check(circuit, aut, spec, qp, required))
                    std::clog << "Qubit ordering gate span sum: " << spans->first << " -> "
                              << spans->second << ".\n";
            } else if (required) {
                THROW_AUTOQ_ERROR("--reorder does not support loop invariants.");
            }
        } else if (required) {
            THROW_AUTOQ_ERROR("--reorder requires concrete ancilla specifications.");
        }
    }
    const auto parse_end = std::chrono::steady_clock::now();
    aut.execution_stats()->startFromFileToAutomata = parse_start;
    aut.execution_stats()->endFromFileToAutomata = parse_end;
    const auto weighted_option = params.find(kWeightedOption);
    const bool require_swta = weighted_option != params.end() && weighted_option->second != "auto";
    if constexpr (std::is_same_v<Symbol, AUTOQ::Symbol::Concrete>) {
        // HSL describes state sets. Its generated colors need not correspond across files.
        const bool require_single_color_word = pre.ends_with(".hsl") && mode == InclusionMode::IndependentColors;
        if (require_swta || (weighted_option != params.end() && autVec.empty()
                            && AUTOQ::weighted_circuit_supported(circuit)
                            && AUTOQ::WeightedAutomata::supports(aut, spec, require_single_color_word))) {
            if (const auto dump = params.find(kDumpSwtaOption); dump != params.end())
                dump_swta_specifications(dump->second, 1, aut, spec, qp, aut.qubitNum, "", "");
            AUTOQ::WeightedAutomata weighted(aut);
            auto [initial_states, initial_rules] = weighted.size();
            bool verify = aut.execute(circuit, qp, autVec, params, &weighted);
            auto [states, rules] = weighted.size();
            auto algorithm = AUTOQ::WeightedInclusion::Dispatch;
            if (auto selection = params.find(kWeightedInclusionOption); selection != params.end()) {
                if (selection->second == "karr")
                    algorithm = AUTOQ::WeightedInclusion::LinearInvariant;
                else if (selection->second == "product")
                    algorithm = AUTOQ::WeightedInclusion::Product;
                else
                    algorithm = AUTOQ::WeightedInclusion::Automatic;
            }
            auto include_start = chrono::steady_clock::now();
            verify &= weighted.color_included_in(spec, weighted_option->second == "exact", algorithm);
            auto include_time = chrono::steady_clock::now() - include_start;
            const auto& stats = *aut.execution_stats();
            if (latex) {
                using Convert = AUTOQ::Util::Convert;
                std::cout << aut.qubitNum << " & " << stats.gateCount
                          << " & " << initial_states << " & " << states
                          << " & " << initial_rules << " & " << rules
                          << " & " << Convert::ToString(stats.stop_execute - stats.start_execute)
                          << " & " << Convert::ToString(include_time) << (verify ? "" : " X")
                          << " & " << Convert::ToString(parse_end - parse_start);
            } else {
                std::clog << "SWTA before inclusion: " << states << " states, " << rules
                          << " transitions.\n";
                print_verification_result(aut.qubitNum, stats.gateCount, verify, start);
            }
            return;
        }
    } else if (require_swta) {
        THROW_AUTOQ_ERROR("The SWTA backend currently requires concrete preconditions and postconditions.");
    }
    if (params.contains(kDumpSwtaOption))
        THROW_AUTOQ_ERROR("--dump-swta requires the concrete SWTA backend.");
    bool verify = aut.execute(circuit, qp, autVec, params);
    if constexpr (std::is_same_v<Symbol, AUTOQ::Symbol::Concrete>) {
        if (auto option = params.find(AUTOQ::color_packing_parameter);
            option != params.end() && mode == InclusionMode::SameColorSequence) {
            auto packing = AUTOQ::parse_color_packing(option->second);
            AUTOQ::pack_colors(spec, packing, AUTOQ::ColorPalette::Project);
        }
    }
    verify &= aut.scaled_inclusion(std::move(spec), mode);
    if (latex)
        aut.print_stats();
    else
        print_verification_result(aut.qubitNum, aut.execution_stats()->gateCount, verify, start);
}

static void run_verification(const std::string& pre, const std::string& post, const std::string& circuit,
                             const ParameterMap& params, bool latex, InclusionMode mode,
                             const chrono::steady_clock::time_point& start) {
    auto spec1 = ReadAutomaton(post, AutomatonRole::Postcondition);
    auto pre1 = ReadAutomaton(pre);
    if (std::holds_alternative<AUTOQ::SymbolicAutomata>(spec1) || std::holds_alternative<AUTOQ::SymbolicAutomata>(pre1) || AUTOQ::SymbolicAutomata::check_the_invariants_types(circuit) == "Symbolic") {
        if (std::holds_alternative<AUTOQ::PredicateAutomata>(pre1))
            THROW_AUTOQ_ERROR(EM::kPredicatePrecondition);
        run_verification_impl<AUTOQ::Symbol::Symbolic>(pre, post, circuit, params, latex, mode, start);
    } else if (std::holds_alternative<AUTOQ::PredicateAutomata>(spec1)) {
        THROW_AUTOQ_ERROR(EM::kPredicateAutomataPost);
    } else if (std::holds_alternative<AUTOQ::ConcreteAutomata>(spec1)) {
        std::visit([](auto&& arg) {
            if constexpr (!std::is_same_v<std::decay_t<decltype(arg)>, AUTOQ::ConcreteAutomata>)
                THROW_AUTOQ_ERROR(EM::kConcretePostPre);
        }, pre1);
        run_verification_impl<AUTOQ::Symbol::Concrete>(pre, post, circuit, params, latex, mode, start);
    } else {
        THROW_AUTOQ_ERROR(EM::kUnsupportedPostType);
    }
}

static void run_ancilla_verification(const std::string& circuit, const std::vector<std::string>& clean,
                                     const std::vector<std::string>& dirty, bool lsta, bool no_reorder,
                                     const std::string& dirty_method, bool decompose_shift, bool json_stats,
                                     bool dump_only, bool compact_2m,
                                     const ParameterMap& params, const chrono::steady_clock::time_point& start) {
    if (compact_2m) {
        if (dirty_method != "2m") THROW_AUTOQ_ERROR("--compact-2m requires --dirty-method 2m.");
        const std::filesystem::path directory(params.at(kDumpSwtaOption));
        std::filesystem::create_directories(directory);
        const auto path = directory / "product-swta.jsonl";
        if (std::filesystem::exists(path))
            THROW_AUTOQ_ERROR("SWTA specification pack already exists: " + path.string());
        std::ofstream output(path);
        AUTOQ::write_2m_specification_pack(output, circuit, clean, dirty, no_reorder);
        output.close();
        if (!output) THROW_AUTOQ_ERROR("Failed to finish writing the compact 2m specification pack.");
        std::cout << "Exported " << 2 * dirty.size() << " SWTA specifications.\n";
        return;
    }
    auto seconds = [](auto duration) { return chrono::duration<double>(duration).count(); };
    auto phase = [&](const char* name, const char* basis, const std::string& target) {
        if (json_stats)
            std::cout << "BENCH_PHASE {\"phase\":\"" << name << "\",\"basis\":\"" << basis
                      << "\",\"target\":\"" << target << "\"}" << std::endl;
    };
    bool holds = true;
    int gates = 0;
    int qubits = 0;
    std::size_t check_index = 0;
    auto run_check = [&](AUTOQ::AncillaCheck check, const std::string& target, const char* basis) {
        phase("setup", basis, target);
        const auto setup = chrono::steady_clock::now();
        auto [pre, post] = AUTOQ::make_ancilla_specifications(check.fixed_zero, check.preserve_basis);
        auto& wire_to_level = check.wire_to_level;
        const auto initial_order = check.basis_selector ? wire_to_level : std::vector<int>{};
        std::istringstream qasm(std::move(check.circuit));
        std::optional<std::pair<std::uint64_t, std::uint64_t>> spans;
        if (!no_reorder) {
            std::vector<bool> pinned;
            if (check.shift) {
                pinned.resize(check.fixed_zero.size());
                pinned[wire_to_level[check.shift->first_selector]] = true;
                pinned[wire_to_level[check.shift->second_selector]] = true;
                for (int wire : check.shift->dirty_wires)
                    pinned[wire_to_level[wire]] = true;
            }
            if (check.basis_selector) {
                pinned.resize(check.fixed_zero.size());
                pinned[wire_to_level[*check.basis_selector]] = true;
            }
            spans = AUTOQ::reorder_ancilla_check(qasm, pre, post, wire_to_level, false, pinned);
            if (spans)
                std::clog << "Qubit ordering gate span sum: " << spans->first << " -> "
                          << spans->second << ".\n";
            qasm.clear();
            qasm.seekg(0);
        }
        if (check.basis_selector) {
            // Reordering operates on the temporary product specification.
            // Build the selector-dependent specification in the chosen order.
            std::vector<bool> fixed_zero(check.fixed_zero.size());
            std::vector<bool> preserve_basis(check.preserve_basis.size());
            for (std::size_t wire = 0; wire < wire_to_level.size(); ++wire) {
                fixed_zero[wire_to_level[wire]] = check.fixed_zero[initial_order[wire]];
                preserve_basis[wire_to_level[wire]] = check.preserve_basis[initial_order[wire]];
            }
            std::tie(pre, post) = AUTOQ::make_selector_ancilla_specifications(fixed_zero, preserve_basis);
        }
        if (pre.qubitNum > check.original_width)
            std::clog << "Single-entailment ancilla check adds " << pre.qubitNum - check.original_width
                      << " verification qubits.\n";
        if (const auto dump = params.find(kDumpSwtaOption); dump != params.end())
            dump_swta_specifications(dump->second, ++check_index, pre, post, wire_to_level,
                                     check.original_width, basis, target);
        if (dump_only) return;
        std::unique_ptr<AUTOQ::WeightedAutomata> weighted;
        if (!lsta)
            weighted = std::make_unique<AUTOQ::WeightedAutomata>(pre);
        const auto initial = weighted ? weighted->size() :
            std::pair<std::size_t, std::size_t>(pre.stateNum, pre.count_transitions());
        phase("execute", basis, target);
        const auto execute = chrono::steady_clock::now();
        bool passed = pre.execute(qasm, wire_to_level, {}, params, weighted.get(),
                                  check.shift ? &*check.shift : nullptr);
        const auto executed = chrono::steady_clock::now();
        const auto final = weighted ? weighted->size() :
            std::pair<std::size_t, std::size_t>(pre.stateNum, pre.count_transitions());
        if (weighted)
            std::clog << "SWTA before inclusion: " << final.first << " states, " << final.second << " transitions.\n";
        phase("inclusion", basis, target);
        const auto include = chrono::steady_clock::now();
        if (weighted)
            passed &= weighted->color_included_in(post);
        else
            passed &= pre.scaled_inclusion(std::move(post), InclusionMode::SameColorSequence);
        const auto finished = chrono::steady_clock::now();
        const auto gate_count = pre.execution_stats()->gateCount;
        holds &= passed;
        qubits = pre.qubitNum;
        gates += gate_count;
        if (json_stats) {
            std::ostringstream record;
            record << std::setprecision(10) << "BENCH_LEG {\"target\":\"" << target
                   << "\",\"basis\":\"" << basis << "\",\"pass\":" << (passed ? "true" : "false")
                   << ",\"qubits\":" << pre.qubitNum << ",\"gates\":" << gate_count
                   << ",\"setup_s\":" << seconds(execute - setup)
                   << ",\"gate_execution_s\":" << seconds(executed - execute)
                   << ",\"inclusion_s\":" << seconds(finished - include)
                   << ",\"elapsed_s\":" << seconds(finished - start)
                   << ",\"initial_states\":" << initial.first << ",\"initial_transitions\":" << initial.second
                   << ",\"states\":" << final.first << ",\"transitions\":" << final.second;
            if (spans)
                record << ",\"gate_span_before\":" << spans->first << ",\"gate_span_after\":" << spans->second;
            if (!wire_to_level.empty()) {
                record << ",\"wire_to_level\":[" << wire_to_level.front();
                for (std::size_t i = 1; i < wire_to_level.size(); ++i)
                    record << ',' << wire_to_level[i];
                record << ']';
            }
            std::cout << record.str() << '}' << std::endl;
        }
    };
    phase("load", "", "");
    if (dirty_method == "2m") {
        AUTOQ::for_each_dirty_check(circuit, clean, dirty,
            [&](AUTOQ::AncillaCheck check, const std::string& target, bool plus) {
                run_check(std::move(check), target, plus ? "X" : "Z");
            });
    } else if (dirty_method == "two") {
        auto [basis, plus] = AUTOQ::make_register_dirty_checks(circuit, clean, dirty);
        run_check(std::move(basis), "", "Z-all");
        run_check(std::move(plus), "", "X-all");
    } else if (dirty_method == "two-selector") {
        run_check(AUTOQ::make_selector_dirty_check(circuit, clean, dirty), "", "Z-X-selector");
    } else {
        const auto shift_mode = lsta || no_reorder ? AUTOQ::DirtyShift::LegacyGates
            : decompose_shift ? AUTOQ::DirtyShift::MatchedGates : AUTOQ::DirtyShift::Direct;
        run_check(AUTOQ::make_ancilla_check(circuit, clean, dirty, shift_mode),
                  dirty.size() == 1 ? dirty.front() : clean.size() == 1 && dirty.empty() ? clean.front() : "",
                  dirty.empty() ? "Z" : "joint");
    }
    if (dump_only)
        std::cout << "Exported " << check_index << " SWTA specifications.\n";
    else
        print_verification_result(qubits, gates, holds, start);
}

static void classify_ancilla_register(const std::string& circuit, const std::string& register_name,
                                      const ParameterMap& params, bool json_stats) {
    auto check = AUTOQ::make_ancilla_register_check(circuit, register_name);
    auto [pre, all_pairs] = AUTOQ::make_ancilla_specifications(check.fixed_zero);
    std::istringstream qasm(std::move(check.circuit));
    AUTOQ::WeightedAutomata weighted(pre);
    if (!pre.execute(qasm, check.wire_to_level, {}, params, &weighted))
        THROW_AUTOQ_ERROR("Register classification requires successful unitary execution.");

    // The circuit has already decoded the Bell pairs. A pair that is always
    // |00> certifies dirty safety on its target. All other pairs can stay
    // decoded because their local operations commute with this pair's test.
    const bool all_dirty = weighted.color_included_in(all_pairs);
    std::vector<bool> pair_mask(check.fixed_zero.size());
    std::size_t dirty_count = 0, clean_only = 0, neither = 0;
    for (std::size_t index = 0; index < check.pairs.size(); ++index) {
        const auto [target, reference] = check.pairs[index];
        bool dirty_safe = all_dirty;
        bool clean_safe = true;
        if (!dirty_safe) {
            pair_mask[target] = pair_mask[reference] = true;
            dirty_safe = weighted.color_included_in(AUTOQ::make_ancilla_specifications(pair_mask).second);
            pair_mask[target] = pair_mask[reference] = false;
        }
        if (!dirty_safe) {
            // Undo the final Hadamard on this pair. The reference still holds
            // input XOR output, so target=1 and reference=1 implies input=0.
            weighted.H(target + 1);
            clean_safe = weighted.color_included_in(AUTOQ::prohibit_joint_one(pre.qubitNum, target, reference));
            weighted.H(target + 1);
        }
        const char* classification = "neither";
        if (dirty_safe) {
            ++dirty_count;
            classification = "dirty-safe";
        } else if (clean_safe) {
            ++clean_only;
            classification = "clean-only";
        } else {
            ++neither;
        }
        const auto label = register_name + "[" + std::to_string(index) + "]";
        std::cout << label << ' ' << classification << '\n';
        if (json_stats)
            std::cout << "ANCILLA_CLASS {\"target\":\"" << label << "\",\"classification\":\""
                      << classification << "\"}" << std::endl;
    }
    std::cout << "Register " << register_name << " has " << dirty_count << " dirty-safe, " << clean_only
              << " clean-only, and " << neither << " neither.\n";
    if (json_stats)
        std::cout << "ANCILLA_SUMMARY {\"register\":\"" << register_name << "\",\"dirty_safe\":" << dirty_count
                  << ",\"clean_only\":" << clean_only << ",\"neither\":" << neither
                  << ",\"circuit_executions\":1}" << std::endl;
}

int main(int argc, char **argv) {
try {
    // set_timeout(600);
#ifndef __EMSCRIPTEN__  // WebAssembly has no floating-point exception traps
    feenableexcept(FE_ALL_EXCEPT & ~FE_INEXACT);
#endif

    CLI::App app{"AutoQ 2.0: An automata-based C++ tool for quantum program verification."};
    std::string pre, circuit, post, circuit1, circuit2;

    bool summarize_loops = false;
    CLI::App* execution = app.add_subcommand("ex", "Execute a quantum circuit with a given precondition.");
    execution->add_option(kOptPreHsl, pre, kPreFileOpt)->required()->type_name("");
    execution->add_option(kOptCircuitQasm, circuit, kCircuitFileOpt)->required()->type_name("");
    execution->add_flag("--loopsum", summarize_loops, kLoopsumOpt);
    execution->callback([&]() {
        adjust_N_in_nTuple(circuit);
    });

    bool latex = false;
    bool color_inclusion = false;
    bool swta = false;
    bool lsta = false;
    bool swta_exact = false;
    bool reorder = false;
    bool no_reorder = false;
    std::string swta_inclusion;
    std::string color_packing;
    std::string dump_swta;
    CLI::App* verification = app.add_subcommand("ver", "Verify the execution result against a given postcondition.");
    verification->add_option(kOptPreHsl, pre, kPreFileOpt)->required()->type_name("");
    verification->add_option(kOptCircuitQasm, circuit, kCircuitFileOpt)->required()->type_name("");
    verification->add_option(kOptPostHsl, post, kPostFileOpt)->required()->type_name("");
    auto* verification_loop_option = verification->add_flag("--loopsum", summarize_loops, kLoopsumOpt);
    verification->add_flag("--color-inclusion", color_inclusion, "Require same-color inclusion on the LSTA backend. SWTA always uses it.");
    auto* swta_option = verification->add_flag("--swta", swta,
        "Require SWTA. Eligible concrete unitary circuits use SWTA by default.");
    auto* exact_option = verification->add_flag("--swta-exact", swta_exact,
        "Require SWTA and check exact amplitudes at concrete leaves.");
    auto* swta_inclusion_option = verification->add_option("--swta-inclusion", swta_inclusion,
        "Require SWTA with the selected inclusion algorithm. Single-root postconditions use Karr by default.")
        ->check(CLI::IsMember(std::vector<std::string>{"product", "karr", "automatic"}));
    auto* dump_option = verification->add_option("--dump-swta", dump_swta,
        "Write the precondition and postcondition SWTA JSON files to a fresh check directory.");
    verification->add_flag("--lsta", lsta, "Use the original LSTA execution and inclusion backend.")
        ->excludes(swta_option)->excludes(exact_option)->excludes(swta_inclusion_option)->excludes(dump_option);
    auto* packing_option = verification->add_option("--pack-colors", color_packing,
        "Recode colors after a gate using gate:source-widths:target-bit-groups, for example 1:11:-/1+2.");
    auto* reorder_option = verification->add_flag("--reorder", reorder,
        "Require automatic qubit ordering for this ancilla check.")
        ->excludes(verification_loop_option)->excludes(packing_option);
    verification->add_flag("--no-reorder", no_reorder,
        "Keep the input qubit order. Eligible ancilla checks reorder by default.")
        ->excludes(reorder_option);
    verification->add_flag("-l,--latex", latex, kLatexOpt);
    verification->callback([&]() {
        adjust_N_in_nTuple(circuit);
    });

    std::vector<std::string> clean, dirty;
    std::string dirty_method = "single";
    std::string register_name;
    bool decompose_shift = false;
    bool ancilla_stats = false;
    bool dump_only = false, compact_2m = false;
    CLI::App* ancilla = app.add_subcommand("ancilla", "Check clean and dirty ancilla restoration.");
    ancilla->add_option(kOptCircuitQasm, circuit, kCircuitFileOpt)->required()->type_name("");
    auto* clean_option = ancilla->add_option("--clean", clean, "Comma-separated clean qubits. Use zero-based indices or register references.")
        ->delimiter(',')->expected(1)->allow_extra_args(false)->take_all();
    auto* dirty_option = ancilla->add_option("--dirty", dirty, "Comma-separated dirty qubits. Use zero-based indices or register references.")
        ->delimiter(',')->expected(1)->allow_extra_args(false)->take_all();
    auto* dirty_method_option = ancilla->add_option("--dirty-method", dirty_method,
        "Dirty verification strategy: single (default), two register-wide checks, two-selector (one combined check), or 2m per-wire checks.")
        ->check(CLI::IsMember(std::vector<std::string>{"single", "two", "two-selector", "2m"}));
    auto* decompose_shift_option = ancilla->add_flag("--decompose-dirty-shift", decompose_shift,
        "Use the gate decomposition on the same qubit order as the direct SWTA shift.");
    ancilla->add_flag("--stats-json", ancilla_stats, "Print JSON records for the checks or classifications.");
    auto* ancilla_lsta_option = ancilla->add_flag("--lsta", lsta, "Use LSTA with same-color inclusion.");
    auto* ancilla_dump_option = ancilla->add_option("--dump-swta", dump_swta,
        "Write each entailment's precondition and postcondition SWTA JSON files to a separate check directory.")
        ->excludes(ancilla_lsta_option);
    auto* dump_only_option = ancilla->add_flag("--dump-swta-only", dump_only,
        "Generate all specifications without executing the circuit.")->needs(ancilla_dump_option);
    ancilla->add_flag("--compact-2m", compact_2m,
        "Write an exact compact 2m product SWTA specification pack.")->needs(dump_only_option);
    ancilla->add_option("--classify-register", register_name, "Classify every qubit in this QASM quantum register with SWTA.")
        ->excludes(clean_option)->excludes(dirty_option)->excludes(dirty_method_option)
        ->excludes(ancilla_lsta_option)->excludes(decompose_shift_option)->excludes(ancilla_dump_option);
    ancilla->add_flag("--no-reorder", no_reorder, "Keep the original qubit order.");
    ancilla->callback([&]() {
        adjust_N_in_nTuple(circuit);
    });

    CLI::App* equivalence_checking = app.add_subcommand("eq", "Check equivalence of two given quantum circuits.");
    equivalence_checking->add_option(kOptCircuit1Qasm, circuit1, kCircuitFileOpt)->required()->type_name("");
    equivalence_checking->add_option(kOptCircuit2Qasm, circuit2, kCircuitFileOpt)->required()->type_name("");
    equivalence_checking->add_flag("--loopsum", summarize_loops, kLoopsumOpt);
    equivalence_checking->add_flag("-l,--latex", latex, kLatexOpt);
    equivalence_checking->callback([&]() {
        adjust_N_in_nTuple(circuit1);
        adjust_N_in_nTuple(circuit2);
    });

    CLI::App* print = app.add_subcommand("print", "Print the set of quantum states.");
    print->add_option(kOptStatesHsl, pre, kStatesFileOpt)->required()->type_name("");

    CLI::Option* version = app.add_flag("-v,--version", "Print the full Git commit hash ID.");

    // bool short_time = false, long_time = false;
    // app.add_flag("-t", short_time, "print times");
    // app.add_flag("--time", long_time, "print times");
    CLI11_PARSE(app, argc, argv); // Parse the command-line arguments

    if (*version) {
        AUTOQ::Util::Log::info(AUTOQ_GIT_SHA);
        return 0;
    }

    auto start = chrono::steady_clock::now();
    // bool runConcrete; // or runSymbolic
    ParameterMap params;
    params[kParamLoop] = kLoopManual;
    if (summarize_loops) {
        params[kParamLoop] = kLoopSymbolic;
    }
    if (!dump_swta.empty()) params[kDumpSwtaOption] = dump_swta;
    if (execution->parsed()) {
        run_execution(pre, circuit, params);
    } else if (verification->parsed()) {
        const auto mode = color_inclusion ? InclusionMode::SameColorSequence : InclusionMode::IndependentColors;
        if (swta || swta_exact || swta_inclusion_option->count())
            params[kWeightedOption] = swta_exact ? "exact" : "scaled";
        else if (!lsta && !summarize_loops && !packing_option->count())
            params[kWeightedOption] = "auto";
        if (swta_inclusion_option->count())
            params[kWeightedInclusionOption] = swta_inclusion;
        if (packing_option->count())
            params[AUTOQ::color_packing_parameter] = color_packing;
        if (!no_reorder && !summarize_loops && !packing_option->count())
            params[kReorderAncillaOption] = reorder ? "required" : "auto";
        run_verification(pre, post, circuit, params, latex, mode, start);
    } else if (ancilla->parsed()) {
        if (register_name.empty())
            run_ancilla_verification(circuit, clean, dirty, lsta, no_reorder, dirty_method,
                                     decompose_shift, ancilla_stats, dump_only, compact_2m, params, start);
        else
            classify_ancilla_register(circuit, register_name, params, ancilla_stats);
    } else if (equivalence_checking->parsed()) {
        run_equivalence(circuit1, circuit2, params, latex, start);
    } else if (print->parsed()) {
        auto aut = ReadAutomaton(pre);
        std::visit([](auto& aut){
            aut.print_language();
        }, aut);
    } else {
        THROW_AUTOQ_ERROR(EM::kNoMode);
    }
    /**************/
    // if (long_time) {
    //     if (runConcrete)
    //         std::cout << "=\n"
    //                 << "The total time spent on gate operations (excluding remove_useless and reduce) is [" << AUTOQ::Util::Convert::ToString(AUTOQ::ConcreteAutomata::total_gate_time - AUTOQ::ConcreteAutomata::total_removeuseless_time - AUTOQ::ConcreteAutomata::total_reduce_time) << "].\n"
    //                 << "The total time spent on remove_useless(...) is [" << AUTOQ::Util::Convert::ToString(AUTOQ::ConcreteAutomata::total_removeuseless_time) << "].\n"
    //                 << "The total time spent on reduce(...) is [" << AUTOQ::Util::Convert::ToString(AUTOQ::ConcreteAutomata::total_reduce_time) << "].\n"
    //                 << "The total time spent on check_inclusion(...) is [" << AUTOQ::Util::Convert::ToString(AUTOQ::ConcreteAutomata::total_include_time) << "].\n";
    //     else
    //         std::cout << "=\n"
    //                 << "The total time spent on gate operations (excluding remove_useless and reduce) is [" << AUTOQ::Util::Convert::ToString(AUTOQ::SymbolicAutomata::total_gate_time - AUTOQ::SymbolicAutomata::total_removeuseless_time - AUTOQ::SymbolicAutomata::total_reduce_time) << "].\n"
    //                 << "The total time spent on remove_useless(...) is [" << AUTOQ::Util::Convert::ToString(AUTOQ::SymbolicAutomata::total_removeuseless_time) << "].\n"
    //                 << "The total time spent on reduce(...) is [" << AUTOQ::Util::Convert::ToString(AUTOQ::SymbolicAutomata::total_reduce_time) << "].\n"
    //                 << "The total time spent on check_inclusion(...) is [" << AUTOQ::Util::Convert::ToString(AUTOQ::SymbolicAutomata::total_include_time) << "].\n";
    // }
    /**************/
} catch (AutoQError &e) {
    AUTOQ::Util::Log::error(e.what());
    return 1;
} catch (const std::exception &e) {
    // Anything else is a bug or an input AutoQ does not check yet; report it
    // like an AutoQ error instead of aborting.
    AUTOQ::Util::Log::error(std::string("[ERROR] ") + e.what());
    return 1;
} catch (...) {
    AUTOQ::Util::Log::error("[ERROR] Unknown exception.");
    return 1;
}
    return 0;
}
