/**
 * QASM execution: parse and run circuits, loops, gates.
 * - execute(filename), parse_for_loop_body, qubit_operands.
 * - handle_while_loop_start, handle_if_block_start, handle_else, handle_closing_brace.
 * - single_gate_execute, check_the_invariants_types.
 */
#include "autoq/error_messages.hh"
#include "autoq/symbol/concrete.hh"
#include "autoq/symbol/symbolic.hh"
#include "autoq/symbol/predicate.hh"
#include "autoq/util/string.hh"
#include "autoq/loop_summarization.hh"
#include "autoq/aut_description.hh"
#include "autoq/stemmed.hh"
#include "autoq/parsing/parser/timbuk_parser.hh"
#include "autoq/parsing/ExtendedDirac/EvaluationVisitor.h"
#include "autoq/parsing/angle.hh"
#include <algorithm>
#include <cctype>
#include <cstring>
#include <deque>
#include <regex>
#include <fstream>
#include <filesystem>
#include <functional>
#include <limits>
#include <numeric>
#include <sstream>

namespace {

const std::sregex_iterator kRegexEnd;

/** Reads lines from \a qasm until a line starting with "}". Sets \a in_loop to false on success.
 *  (\a is Doxygen syntax: it marks the following word as a parameter name.) */
std::vector<std::string> parse_for_loop_body(std::ifstream& qasm, bool& in_loop) {
    std::vector<std::string> loop_body;
    std::string line;
    while (std::getline(qasm, line)) {
        line = AUTOQ::String::strip_line_comment(line);
        if (line.empty() || line.find("/*") == 0 || line.find("{") == 0)
            continue;
        if (line.find("}") == 0) {
            in_loop = false;
            return loop_body;
        }
        loop_body.push_back(line);
    }
    THROW_AUTOQ_ERROR(AUTOQ::ErrorMessages::kLoopNotEnded);
}

// QASM operands are "name[n]", not every digit run. "ry(pi/2) qb[0]" must not
// treat the 2 in the angle as a qubit, and a missing "[n]" is an input error (#24).
std::vector<int> qubit_operands(const std::string& region, const std::string& line, int expected,
                                int qubitNum, const std::vector<int>& qubit_permutation) {
    static const std::regex kOperand(R"([A-Za-z_]\w*\[(\d+)\])");
    std::vector<int> raw;
    for (std::sregex_iterator it(region.begin(), region.end(), kOperand); it != kRegexEnd; ++it)
        raw.push_back(atoi(it->str(1).c_str()));
    if (static_cast<int>(raw.size()) != expected)
        THROW_AUTOQ_ERROR("Expected " + std::to_string(expected) + " qubit operand(s) in \"" + line + "\".");
    std::vector<int> pos;
    pos.reserve(raw.size());
    for (int i = 0; i < static_cast<int>(raw.size()); ++i) {
        int index = raw[i];
        if (index < 0 || index >= qubitNum || static_cast<size_t>(index) >= qubit_permutation.size())
            THROW_AUTOQ_ERROR("Qubit index " + std::to_string(index) + " is outside [0, " + std::to_string(qubitNum) + ") in \"" + line + "\".");
        for (int j = 0; j < i; ++j) {
            if (raw[j] == index)
                THROW_AUTOQ_ERROR("Qubit index " + std::to_string(index) + " is repeated in \"" + line + "\".");
        }
        pos.push_back(1 + qubit_permutation[index]);
    }
    return pos;
}

}  // namespace

namespace EM = AUTOQ::ErrorMessages;

namespace {
// Parses the guard of an if/while line, "(c[0])" or "(!c[0])", and returns the
// qubit that was measured into that bit and whether the guard is negated.
std::pair<int, bool> parse_measurement_guard(const std::string& line, const std::string& keyword,
                                             const std::map<std::string, int>& var_is_measure_what_qubit) {
    static const std::regex varR("\\((.*)\\)");
    std::smatch match;
    if (!std::regex_search(line, match, varR))
        THROW_AUTOQ_ERROR("Invalid " + keyword + " guard: expected (var) in \"" + line + "\".");
    std::string var = AUTOQ::String::trim(match.str(1));
    bool negate = !var.empty() && var.front() == '!';
    if (negate)
        var = AUTOQ::String::trim(var.substr(1));
    if (var.empty())
        THROW_AUTOQ_ERROR("Empty " + keyword + " guard in \"" + line + "\".");
    auto it = var_is_measure_what_qubit.find(var);
    if (it == var_is_measure_what_qubit.end())
        THROW_AUTOQ_ERROR("The " + keyword + " guard variable \"" + var + "\" in \"" + line + "\" was not assigned by a measurement.");
    return {it->second, negate};
}

bool starts_word(const std::string& s, size_t i, const char* word) {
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

// One statement, or one of {, }, else, if (...), while (...). Newlines are not
// tokens: the caller pulls the next line only when this queue is empty (#27).
enum class QasmTokKind { If, While, Else, LBrace, RBrace, Stmt };

struct QasmTok {
    QasmTokKind kind;
    std::string text;
};

size_t end_of_guard(const std::string& line, size_t i) {
    const size_t open = line.find('(', i);
    if (open == std::string::npos)
        return std::string::npos;
    int depth = 0;
    for (size_t j = open; j < line.size(); ++j) {
        if (line[j] == '(')
            ++depth;
        else if (line[j] == ')') {
            --depth;
            if (depth == 0)
                return j + 1;
        }
    }
    return std::string::npos;
}

size_t next_special(const std::string& line, size_t i) {
    for (size_t j = i; j < line.size(); ++j) {
        if (line[j] == '{' || line[j] == '}')
            return j;
        if (starts_word(line, j, "else") || starts_word(line, j, "if") || starts_word(line, j, "while"))
            return j;
    }
    return std::string::npos;
}

void push_line_tokens(const std::string& line, std::deque<QasmTok>& out) {
    // for owns the following lines itself, and a gate header may contain braces.
    if (line.find("for ") == 0 || line.find("gate ") == 0) {
        out.push_back({QasmTokKind::Stmt, line});
        return;
    }
    size_t i = 0;
    while (i < line.size()) {
        while (i < line.size() && std::isspace(static_cast<unsigned char>(line[i])))
            ++i;
        if (i >= line.size())
            break;
        if (starts_word(line, i, "if") || starts_word(line, i, "while")) {
            const bool is_if = starts_word(line, i, "if");
            const size_t end = end_of_guard(line, i);
            if (end == std::string::npos) {
                out.push_back({QasmTokKind::Stmt, AUTOQ::String::trim(line.substr(i))});
                return;
            }
            out.push_back({is_if ? QasmTokKind::If : QasmTokKind::While,
                           AUTOQ::String::trim(line.substr(i, end - i))});
            i = end;
        } else if (starts_word(line, i, "else")) {
            out.push_back({QasmTokKind::Else, "else"});
            i += 4;
        } else if (line[i] == '{') {
            out.push_back({QasmTokKind::LBrace, "{"});
            ++i;
        } else if (line[i] == '}') {
            out.push_back({QasmTokKind::RBrace, "}"});
            ++i;
        } else {
            const size_t end = next_special(line, i);
            const std::string stmt = AUTOQ::String::trim(
                line.substr(i, end == std::string::npos ? std::string::npos : end - i));
            if (!stmt.empty())
                out.push_back({QasmTokKind::Stmt, stmt});
            if (end == std::string::npos)
                return;
            i = end;
        }
    }
}
}  // namespace

template <typename Symbol>
bool AUTOQ::Automata<Symbol>::execute(const std::string &filename, std::vector<int> qubit_permutation, const std::vector<AUTOQ::Automata<Symbol>> &loopInvariants, ParameterMap params) {
    return execute(filename.c_str(), qubit_permutation, loopInvariants, params);
}
template <typename Symbol>
bool AUTOQ::Automata<Symbol>::execute(const char *filename, std::vector<int> qubit_permutation, const std::vector<AUTOQ::Automata<Symbol>> &loopInvariants, ParameterMap params) {
    if (params.find("loop") == params.end()) params["loop"] = "manual";
    initialize_stats();
    if (qubit_permutation.empty()) {
        qubit_permutation.resize(qubitNum);
        std::iota(qubit_permutation.begin(), qubit_permutation.end(), 0); // fills with 0..n-1
    }

    int loopInvariantCounter = 0;
    bool verify = true;
    bool inGateDef = false;
    bool inWhileLoop = false;
    bool inIfBlock = false;
    bool inElseBlock = false;
    std::map<std::string, int> var_is_measure_what_qubit;
    std::string while_measurement_guard;
    AUTOQ::Automata<Symbol> I, measure_to_continue, measure_to_break, measure_to_else, result_after_if;
    std::ifstream qasm(filename);
    const AUTOQ::QasmRegexes qasm_re{};

    if (!qasm.is_open()) THROW_AUTOQ_ERROR(std::string(EM::kOpenFilePrefix) + filename + ".");
    std::string previous_line;
    std::deque<QasmTok> tokens;

    auto pull_line = [&]() -> bool {
        std::string line;
        while (std::getline(qasm, line)) {
            // Strip trailing comments so that text in them is never read as a
            // gate (#42). Loop-invariant file names after "while (...) {" are
            // read in separate passes over the file.
            line = AUTOQ::String::strip_line_comment(line);
            if (line.empty())
                continue;
            if (inGateDef) {
                if (line.find('}') != std::string::npos)
                    inGateDef = false;
                continue; // simply ignore gate definitions
            }
            push_line_tokens(line, tokens);
            return true;
        }
        return false;
    };
    auto ensure = [&]() -> bool {
        while (tokens.empty()) {
            if (!pull_line())
                return false;
        }
        return true;
    };
    auto expect_lbrace = [&](const std::string& after) {
        if (!ensure() || tokens.front().kind != QasmTokKind::LBrace)
            THROW_AUTOQ_ERROR("Expected '{' after \"" + after + "\".");
        tokens.pop_front();
    };

    bool in_loop = false; // nested loops are not yet taken into consideration
    while (ensure()) {
        const QasmTok tok = tokens.front();
        tokens.pop_front();
        if (tok.kind == QasmTokKind::LBrace) {
            THROW_AUTOQ_ERROR("Unexpected '{'.");
        } else if (tok.kind == QasmTokKind::RBrace) {
            // else binds to this '}', however many blank lines follow (#27).
            const bool closed_if = inIfBlock;
            if (!inWhileLoop && !inIfBlock && !inElseBlock)
                THROW_AUTOQ_ERROR("'}' does not close an if, else, or while.");
            handle_closing_brace(inWhileLoop, inIfBlock, inElseBlock, previous_line, while_measurement_guard,
                I, measure_to_break, measure_to_else, result_after_if, verify);
            if (closed_if && ensure() && tokens.front().kind == QasmTokKind::Else) {
                tokens.pop_front();
                if (ensure() && tokens.front().kind == QasmTokKind::If)
                    THROW_AUTOQ_ERROR("else if is not supported.");
                expect_lbrace("else");
                inElseBlock = true;
                handle_else(measure_to_else);
            }
        } else if (tok.kind == QasmTokKind::Else) {
            THROW_AUTOQ_ERROR("else has no matching if.");
        } else if (tok.kind == QasmTokKind::If || tok.kind == QasmTokKind::While) {
            if (inIfBlock || inElseBlock || inWhileLoop)
                THROW_AUTOQ_ERROR("Nested if or while is not supported.");
            expect_lbrace(tok.text);
            if (tok.kind == QasmTokKind::If) {
                inIfBlock = true;
                handle_if_block_start(tok.text, previous_line, var_is_measure_what_qubit, measure_to_else);
            } else {
                handle_while_loop_start(tok.text, previous_line, loopInvariants, loopInvariantCounter,
                    inWhileLoop, while_measurement_guard, var_is_measure_what_qubit,
                    I, measure_to_continue, measure_to_break, verify);
            }
            previous_line = tok.text;
        } else {
            const std::string& line = tok.text;
            if (line.find("OPENQASM") == 0 || line.find("include ") == 0 || line.find("//") == 0 || line.find("/*") == 0 || line.find("bit") == 0) continue;
            if (line.find("qreg ") == 0 || line.find("qubit") == 0) {
                std::sregex_iterator it(line.begin(), line.end(), qasm_re.digit);
                while (it != kRegexEnd) {
                    if (atoi(it->str().c_str()) != static_cast<int>(qubitNum))
                        THROW_AUTOQ_ERROR(EM::kQubitMismatch);
                    ++it;
                }
            } else if (line.find("for ") == 0) {
                if (in_loop) THROW_AUTOQ_ERROR(EM::kNestedLoops);
                in_loop = true;
                std::smatch match_pieces;
                if (!std::regex_search(line, match_pieces, qasm_re.loop))
                    THROW_AUTOQ_ERROR("Unsupported for-loop header (expected \"for int i in [x:y] {\"): \"" + line + "\".");
                std::vector<std::string> loop_body = parse_for_loop_body(qasm, in_loop);
                execute_loop<Symbol>(loop_body, *this, params, qasm_re, match_pieces, qubit_permutation);
            } else if (line.find("PRINT_STATS") == 0) {
                print_stats(previous_line, true);
            } else if (line.find("PRINT_AUT") == 0) {
                print_aut();
            } else if (line.find("PRINT_LANG") == 0) {
                print_language();
            } else if (line.find("STOP") == 0) {
                break;
            } else if (line.find("gate ") == 0) {
                if (line.find("}") == std::string::npos) {
                    inGateDef = true; // TODO: unsure if this is necessary
                }
            } else if (line.find("=") != std::string::npos && line.find("measure") != std::string::npos) {
                const std::regex m("([^ ]+) *= *measure"); // result = measure problem[4];
                std::sregex_iterator it(line.cbegin(), line.cend(), m);
                if (it == kRegexEnd)
                    THROW_AUTOQ_ERROR("Expected measure assignment (var = measure ...[n]) in \"" + line + "\".");
                std::string result = it->str(1);
                auto qubit = line.substr(line.find("measure") + std::strlen("measure"));
                int pos = qubit_operands(qubit, line, 1, qubitNum, qubit_permutation).at(0);
                var_is_measure_what_qubit[result] = pos;
                // TODO: Actually, we should split the automaton here into two separate copies which
                // are produced from the measurement outcome of 0 and 1, respectively. However, we do
                // not do this for simplicity temporarily.
            } else {
                single_gate_execute(line, qasm_re, qubit_permutation);
            }
            previous_line = line;
        }
        // print_stats(previous_line, true);
        // print_language(("\n" + previous_line + "\n").c_str());
        stats_->stop_execute = std::chrono::steady_clock::now();
    }
    if (inIfBlock || inElseBlock || inWhileLoop)
        THROW_AUTOQ_ERROR("Unclosed if, else, or while at the end of the circuit.");
    qasm.close();
    return verify;
}

template <typename Symbol>
void AUTOQ::Automata<Symbol>::handle_closing_brace(bool& inWhileLoop, bool& inIfBlock, bool& inElseBlock,
    const std::string& previous_line, const std::string& while_measurement_guard,
    Automata<Symbol>& I, Automata<Symbol>& measure_to_break, Automata<Symbol>& measure_to_else,
    Automata<Symbol>& result_after_if, bool& verify) {
    if (inWhileLoop) {
        inWhileLoop = false;
        std::string prev = previous_line;
        std::erase(prev, ' ');
        if (while_measurement_guard != prev)
            THROW_AUTOQ_ERROR("The while loop guard must be repeated at the end of the loop!");
        bool t = this->operator_scaled_inclusion_with_renaming(I);
        verify &= t;
        if (!t) {
            AUTOQ_ERROR("[ERROR] C(measure_to_continue(I)) ⊈ I.");
            fraction_simplification();
            print_language("C(measure_to_continue(I)):\n");
            I.fraction_simplification();
            I.print_language("I:\n");
        }
        *this = measure_to_break;
        stats_->gateCount--;
    } else if (inIfBlock) {
        inIfBlock = false;
        result_after_if = *this;
        *this = this->operator||(measure_to_else);
    } else if (inElseBlock) {
        inElseBlock = false;
        *this = this->operator||(result_after_if);
    }
}

template <typename Symbol>
void AUTOQ::Automata<Symbol>::handle_while_loop_start(const std::string& line, const std::string& previous_line,
    const std::vector<Automata<Symbol>>& loopInvariants, int& loopInvariantCounter,
    bool& inWhileLoop, std::string& while_measurement_guard,
    const std::map<std::string, int>& var_is_measure_what_qubit,
    Automata<Symbol>& I, Automata<Symbol>& measure_to_continue, Automata<Symbol>& measure_to_break, bool& verify) {
    if (previous_line.find("measure") == std::string::npos)
        THROW_AUTOQ_ERROR("The while loop guard must be a measurement operator.");
    while_measurement_guard = previous_line;
    std::erase(while_measurement_guard, ' ');
    inWhileLoop = true;
    auto [pos, negate] = parse_measurement_guard(line, "while", var_is_measure_what_qubit);
    if (loopInvariantCounter >= static_cast<int>(loopInvariants.size()))
        THROW_AUTOQ_ERROR("No loop invariant provided for while loop: \"" + line + "\".");
    I = loopInvariants[loopInvariantCounter++];
    this->remove_useless();
    this->reduce();
    I.remove_useless();
    I.reduce();
    bool t = (*this <<= I);
    verify &= t;
    if (!t) {
        AUTOQ_ERROR("[ERROR] C(P) ⊈ I.");
        fraction_simplification();
        print_language("C(P):\n");
        I.fraction_simplification();
        I.print_language("I:\n");
    }
    // The two splits are program gates. Count them on this automaton, then
    // put the invariant's own stats back.
    auto invariant_stats = I.stats_;
    I.share_execution_stats(this->stats_);
    if (negate) {
        measure_to_continue = I.measure(pos, false);
        measure_to_break = I.measure(pos, true);
    } else {
        measure_to_continue = I.measure(pos, true);
        measure_to_break = I.measure(pos, false);
    }
    I.stats_ = invariant_stats;
    *this = measure_to_continue;
}

template <typename Symbol>
void AUTOQ::Automata<Symbol>::handle_if_block_start(const std::string& line, const std::string& previous_line,
    const std::map<std::string, int>& var_is_measure_what_qubit,
    Automata<Symbol>& measure_to_else) {
    if (previous_line.find("measure") == std::string::npos)
        THROW_AUTOQ_ERROR("The if guard must be a measurement operator.");
    auto [pos, negate] = parse_measurement_guard(line, "if", var_is_measure_what_qubit);
    if (negate) {
        measure_to_else = this->measure(pos, true);
        *this = this->measure(pos, false);
    } else {
        measure_to_else = this->measure(pos, false);
        *this = this->measure(pos, true);
    }
}

template <typename Symbol>
void AUTOQ::Automata<Symbol>::handle_else(const Automata<Symbol>& measure_to_else) {
    *this = measure_to_else;
}

template <typename Symbol>
void AUTOQ::Automata<Symbol>::single_gate_execute(const std::string& line, const AUTOQ::QasmRegexes& re, const std::vector<int>& qubit_permutation) {
    auto operands = [&](int expected) {
        return qubit_operands(line, line, expected, qubitNum, qubit_permutation);
    };
    std::smatch match_rx;
    std::regex_search(line, match_rx, re.rx);
    std::smatch match_rz;
    std::regex_search(line, match_rz, re.rz);

    // Regex-based gates. The angle is parsed by its own regex; the qubit comes
    // from name[n], so a digit inside the angle is not an index.
    if (line.find("rx(") == 0) {
        if (match_rx.size() != 3)
            THROW_AUTOQ_ERROR("Expected 1 qubit operand(s) in \"" + line + "\".");
        Rx(AUTOQ::Parsing::parse_angle_to_rational(match_rx[1].str(), "rx", "(1/2)"), operands(1).at(0));
        return;
    }
    if (line.find("rz(") == 0) {
        if (match_rz.size() != 3)
            THROW_AUTOQ_ERROR("Expected 1 qubit operand(s) in \"" + line + "\".");
        Rz(AUTOQ::Parsing::parse_angle_to_rational(match_rz[1].str(), "rz", "(1/2)"), operands(1).at(0));
        return;
    }
    if (line.find("ry(pi/2) ") == 0 || line.find("ry(pi / 2)") == 0) {
        Ry(operands(1).at(0));
        return;
    }

    // Prefix dispatch table: (check, handler)
    using Handler = std::function<void()>;
    std::vector<std::pair<std::function<bool()>, Handler>> table = {
        {[&]{ return line.find("x ") == 0; }, [&]{ X(operands(1).at(0)); }},
        {[&]{ return line.find("y ") == 0; }, [&]{ Y(operands(1).at(0)); }},
        {[&]{ return line.find("z ") == 0; }, [&]{ Z(operands(1).at(0)); }},
        {[&]{ return line.find("h ") == 0; }, [&]{ H(operands(1).at(0)); }},
        {[&]{ return line.find("s ") == 0; }, [&]{ S(operands(1).at(0)); }},
        {[&]{ return line.find("sdg ") == 0; }, [&]{ Sdg(operands(1).at(0)); }},
        {[&]{ return line.find("t ") == 0; }, [&]{ T(operands(1).at(0)); }},
        {[&]{ return line.find("tdg ") == 0; }, [&]{ Tdg(operands(1).at(0)); }},
        {[&]{ return line.find("cx ") == 0 || line.find("CX ") == 0; }, [&]{
            auto pos = operands(2);
            CX(pos[0], pos[1]);
        }},
        {[&]{ return line.find("cz ") == 0; }, [&]{
            auto pos = operands(2);
            CZ(pos[0], pos[1]);
        }},
        {[&]{ return line.find("ck ") == 0; }, [&]{
            auto pos = operands(2);
            CK(pos[0], pos[1]);
        }},
        {[&]{ return line.find("ccx ") == 0; }, [&]{
            auto pos = operands(3);
            CCX(pos[0], pos[1], pos[2]);
        }},
        {[&]{ return line.find("swap ") == 0; }, [&]{
            auto pos = operands(2);
            Swap(pos[0], pos[1]);
        }},
    };

    for (auto& [check, handler] : table) {
        if (check()) { handler(); return; }
    }

    if (line.length() > 0)
        THROW_AUTOQ_ERROR(std::string(EM::kUnsupportedGatePrefix) + line + ".");
}

template <typename Symbol>
std::string AUTOQ::Automata<Symbol>::check_the_invariants_types(const std::string& filename) {
    std::ifstream qasm(filename);
    if (!qasm.is_open()) THROW_AUTOQ_ERROR(std::string(EM::kOpenFilePrefix) + filename + ".");
    std::string line;
    while (getline(qasm, line)) {
        line = AUTOQ::String::trim(line);
        if (line.find("while") == 0) {  // while (!result) { // loop-invariant.hsl
            std::smatch m;
            if (!std::regex_search(line, m, AUTOQ::kTrailingComment) || AUTOQ::String::trim(m.str(1)).empty())
                THROW_AUTOQ_ERROR("while loop has no `// <loop-invariant file>` comment: \"" + line + "\"");
            std::string dir = (std::filesystem::current_path() / filename).parent_path().string();
            auto invariant = ReadAutomaton(dir + std::string("/") + m.str(1));
            if (std::holds_alternative<AUTOQ::PredicateAutomata>(invariant)) {
                qasm.close();
                THROW_AUTOQ_ERROR(EM::kLoopInvariantPredicate);
            } else if (std::holds_alternative<AUTOQ::SymbolicAutomata>(invariant)) {
                qasm.close();
                return "Symbolic";
            } else if (std::holds_alternative<AUTOQ::ConcreteAutomata>(invariant)) {
            } else {
                qasm.close();
                THROW_AUTOQ_ERROR(EM::kLoopInvariantType);
            }
        }
    }
    qasm.close();
    return "Concrete";
}

// https://bytefreaks.net/programming-2/c/c-undefined-reference-to-templated-class-function
template struct AUTOQ::Automata<AUTOQ::Symbol::Concrete>;
template struct AUTOQ::Automata<AUTOQ::Symbol::Symbolic>;

namespace {

struct StemmedProgram {
    struct BitRegister { size_t offset; size_t width; bool indexed; };

    std::deque<QasmTok> tokens;
    std::string quantum_register;
    int qubits = 0;
    std::map<std::string, BitRegister> registers;
    size_t bits = 0;
    int quantum_statements = 0;
    bool profile = false;
    std::chrono::nanoseconds gate_time{};
    std::chrono::nanoseconds measurement_time{};
    std::vector<int> qubit_permutation;
    AUTOQ::QasmRegexes gate_regexes;

    explicit StemmedProgram(const std::string& path) {
        std::ifstream file(path);
        if (!file)
            THROW_AUTOQ_ERROR(std::string(EM::kOpenFilePrefix) + path + ".");
        for (std::string line; std::getline(file, line);) {
            line = AUTOQ::String::strip_line_comment(line);
            size_t start = 0;
            for (size_t end = line.find(';'); end != std::string::npos; end = line.find(';', start)) {
                push_line_tokens(AUTOQ::String::trim(line.substr(start, end - start + 1)), tokens);
                start = end + 1;
            }
            push_line_tokens(AUTOQ::String::trim(line.substr(start)), tokens);
        }

        static const std::regex qubit_decl(R"(qubit\s*\[\s*(\d+)\s*\]\s+([A-Za-z_]\w*)\s*;)");
        static const std::regex bit_decl(R"(bit(?:\s*\[\s*(\d+)\s*\])?\s+([A-Za-z_]\w*)\s*;)");
        std::smatch match;
        while (!tokens.empty() && tokens.front().kind == QasmTokKind::Stmt) {
            const auto& line = tokens.front().text;
            if (line.starts_with("OPENQASM ") || line.starts_with("include ")) {
                // Headers do not affect execution of the supported built-in gates.
            } else if (std::regex_match(line, match, qubit_decl)) {
                if (!quantum_register.empty() || registers.contains(match[2].str()))
                    THROW_AUTOQ_ERROR("Expected one distinct quantum register in the sLSTA program.");
                qubits = std::stoi(match[1].str());
                quantum_register = match[2].str();
            } else if (std::regex_match(line, match, bit_decl)) {
                const bool indexed = match[1].matched;
                const size_t width = indexed ? std::stoull(match[1].str()) : 1;
                const auto name = match[2].str();
                if (width == 0 || width > std::numeric_limits<size_t>::max() - bits
                    || name == quantum_register || !registers.try_emplace(name, BitRegister{bits, width, indexed}).second)
                    THROW_AUTOQ_ERROR("Invalid or duplicate bit register: " + name + ".");
                bits += width;
            } else {
                break;
            }
            tokens.pop_front();
        }
        if (qubits < 1 || qubits == std::numeric_limits<int>::max())
            THROW_AUTOQ_ERROR("An sLSTA program requires a declaration qubit[n] name; with n > 0.");
        qubit_permutation.resize(qubits);
        std::iota(qubit_permutation.begin(), qubit_permutation.end(), 0);
    }

    size_t classical_bit(const std::string& operand) const {
        static const std::regex syntax(R"(\s*([A-Za-z_]\w*)(?:\s*\[\s*(\d+)\s*\])?\s*)");
        std::smatch match;
        if (std::regex_match(operand, match, syntax)) {
            const auto reg = registers.find(match[1].str());
            if (reg != registers.end() && match[2].matched == reg->second.indexed) {
                const size_t index = match[2].matched ? std::stoull(match[2].str()) : 0;
                if (index < reg->second.width)
                    return reg->second.offset + index;
            }
        }
        THROW_AUTOQ_ERROR("Invalid classical bit: " + operand + ".");
    }

    int qubit_index(const std::string& operand) const {
        static const std::regex syntax(R"(\s*([A-Za-z_]\w*)\s*\[\s*(\d+)\s*\]\s*)");
        std::smatch match;
        if (std::regex_match(operand, match, syntax) && match[1].str() == quantum_register) {
            const auto index = std::stoull(match[2].str());
            if (index < static_cast<size_t>(qubits))
                return static_cast<int>(index);
        }
        THROW_AUTOQ_ERROR("Invalid quantum operand: " + operand + ".");
    }

    void open_block() {
        if (tokens.empty() || tokens.front().kind != QasmTokKind::LBrace)
            THROW_AUTOQ_ERROR("Expected '{' after the sLSTA if or else.");
        tokens.pop_front();
    }

    template <typename Symbol>
    void execute(AUTOQ::StemmedAutomaton<Symbol>& aut, bool block = false) {
        static const std::regex guard(R"(if\s*\(\s*(!?)\s*([^()]+)\))");
        static const std::regex measure(R"(([^=]+)=\s*measure\s+(.+)\s*;)");
        static const std::regex set_assignment(R"(SET\s+([^,;]+),\s*([01])\s*;)");
        static const std::regex not_assignment(R"(NOT\s+([^,;]+);)");
        static const std::regex binary_assignment(R"((COPY|AND|OR|XOR)\s+([^;]+);)");
        static const std::regex forget(R"(forget\s*;)");
        static const std::regex gate(R"(([A-Za-z_]\w*(?:\(.*\))?)\s+([^;]+)\s*;)");
        static const std::map<std::string, AUTOQ::StemmedBinary> operations{
            {"COPY", AUTOQ::StemmedBinary::Copy}, {"AND", AUTOQ::StemmedBinary::And},
            {"OR", AUTOQ::StemmedBinary::Or}, {"XOR", AUTOQ::StemmedBinary::Xor}};
        const auto stored_bit = [&](const std::string& operand) {
            const auto bit = classical_bit(operand);
            if (bit >= aut.classical_bits())
                THROW_AUTOQ_ERROR("Classical bits are unavailable after forget.");
            return bit;
        };
        std::smatch match;
        while (!tokens.empty()) {
            const auto token = std::move(tokens.front());
            tokens.pop_front();
            if (token.kind == QasmTokKind::While)
                THROW_AUTOQ_ERROR("while is not supported for sLSTA programs.");
            if (token.kind == QasmTokKind::RBrace && block)
                return;
            if (token.kind == QasmTokKind::If) {
                if (!std::regex_match(token.text, match, guard))
                    THROW_AUTOQ_ERROR("Expected if (bit) or if (!bit): " + token.text + ".");
                const size_t bit = stored_bit(match[2].str());
                const bool value = match[1].str().empty();
                auto yes = aut.restrict_bit(bit, value);
                auto no = aut.restrict_bit(bit, !value);
                open_block();
                execute(yes, true);
                if (!tokens.empty() && tokens.front().kind == QasmTokKind::Else) {
                    tokens.pop_front();
                    open_block();
                    execute(no, true);
                }
                yes.join(std::move(no));
                aut = std::move(yes);
            } else if (token.kind == QasmTokKind::Stmt && std::regex_match(token.text, match, measure)) {
                const auto start = profile ? std::chrono::steady_clock::now() : std::chrono::steady_clock::time_point{};
                aut.measure_into(stored_bit(match[1].str()), qubit_index(match[2].str()) + 1);
                if (profile)
                    measurement_time += std::chrono::steady_clock::now() - start;
                ++quantum_statements;
            } else if (token.kind == QasmTokKind::Stmt && std::regex_match(token.text, match, set_assignment)) {
                aut.set_bit(stored_bit(match[1].str()), match[2].str() == "1");
            } else if (token.kind == QasmTokKind::Stmt && std::regex_match(token.text, match, not_assignment)) {
                aut.not_bit(stored_bit(match[1].str()));
            } else if (token.kind == QasmTokKind::Stmt && std::regex_match(token.text, match, binary_assignment)) {
                const auto name = match[1].str();
                const auto operands = AUTOQ::String::split_delim(match[2].str(), ',');
                if (operands.size() < 2 || (name != "XOR" && operands.size() != 2))
                    THROW_AUTOQ_ERROR("Invalid operand count for " + name + ".");
                std::vector<size_t> sources;
                for (size_t i = 0; i + 1 < operands.size(); ++i)
                    sources.push_back(stored_bit(operands[i]));
                aut.apply_downward(operations.at(name), sources, stored_bit(operands.back()));
            } else if (token.kind == QasmTokKind::Stmt && std::regex_match(token.text, forget)) {
                aut.forget();
            } else if (token.kind == QasmTokKind::Stmt && std::regex_match(token.text, match, gate)) {
                auto command = match[1].str();
                std::stringstream operands(match[2].str());
                for (std::string operand; std::getline(operands, operand, ',');)
                    command += " " + quantum_register + "[" + std::to_string(qubit_index(operand)) + "]";
                const auto start = profile ? std::chrono::steady_clock::now() : std::chrono::steady_clock::time_point{};
                aut.apply_gate(command + ";", gate_regexes, qubit_permutation);
                if (profile)
                    gate_time += std::chrono::steady_clock::now() - start;
                ++quantum_statements;
            } else {
                THROW_AUTOQ_ERROR("Unsupported sLSTA program statement: " + token.text + ".");
            }
        }
        if (block)
            THROW_AUTOQ_ERROR("Unclosed sLSTA if or else block.");
    }
};

template <typename Symbol>
bool execute_stemmed(StemmedProgram& program, AUTOQ::Automata<Symbol> pre, AUTOQ::Automata<Symbol> post,
                     const AUTOQ::StemmedSizeReporter& report) {
    if (pre.finalStates.size() != 1)
        THROW_AUTOQ_ERROR("The .slsta precondition must have exactly one root state.");
    if (post.finalStates.size() != 1)
        THROW_AUTOQ_ERROR("The .slsta postcondition must have exactly one root state.");
    if (report) {
        report("pre_file", {static_cast<size_t>(pre.stateNum), static_cast<size_t>(pre.count_transitions())});
        report("post_file", {static_cast<size_t>(post.stateNum), static_cast<size_t>(post.count_transitions())});
    }
    AUTOQ::StemmedAutomaton<Symbol> aut(std::move(pre), program.bits, program.qubits);
    const auto post_root = post.finalStates.front();
    const bool post_has_stem = std::any_of(post.transitions.begin(), post.transitions.end(), [&](const auto& entry) {
        const auto& [label, sources] = entry;
        return label.is_internal() && label.symbol().qubit() < 0 && sources.contains(post_root);
    });
    const AUTOQ::StemmedAutomaton<Symbol> spec(std::move(post), post_has_stem ? program.bits : 0, program.qubits);
    if (report) {
        report("pre", aut.size());
        report("post", spec.size());
    }
    program.execute(aut);
    if (report)
        report("after_execution", aut.size());
    // A zero-probability measurement outcome is not a physical CQ output.
    // Keep literal same-color inclusion and symbolic verification unchanged.
    if constexpr (std::is_same_v<Symbol, AUTOQ::Symbol::Concrete>)
        return aut.included_in(spec, report, AUTOQ::InclusionMode::SameColorNonzero);
    else
        return aut.included_in(spec, report);
}

} // namespace

AUTOQ::StemmedVerification AUTOQ::verify_stemmed_program(const std::string& pre, const std::string& circuit,
                                                        const std::string& post, const StemmedSizeReporter& report) {
    StemmedProgram program(circuit);
    program.profile = static_cast<bool>(report);
    using ConcreteParser = Parsing::TimbukParser<Symbol::Concrete>;
    using SymbolicParser = Parsing::TimbukParser<Symbol::Symbolic>;
    bool symbolic_pre = false;
    bool symbolic_post = false;
    auto concrete_pre = ConcreteParser::ReadAutomaton(pre, false, &symbolic_pre, true);
    auto concrete_post = ConcreteParser::ReadAutomaton(post, false, &symbolic_post, true);
    const bool included = symbolic_pre || symbolic_post
        ? execute_stemmed(program, SymbolicParser::ReadAutomaton(pre, true, nullptr, true),
                          SymbolicParser::ReadAutomaton(post, true, nullptr, true), report)
        : execute_stemmed(program, std::move(concrete_pre), std::move(concrete_post), report);
    return {program.qubits, program.quantum_statements, included, program.gate_time, program.measurement_time};
}

AUTOQ::ConcreteAutomata AUTOQ::execute_concrete_stemmed_program(const std::string& pre, const std::string& circuit) {
    StemmedProgram program(circuit);
    auto input = Parsing::TimbukParser<Symbol::Concrete>::ReadAutomaton(pre, true, nullptr, true);
    if (input.finalStates.size() != 1)
        THROW_AUTOQ_ERROR("The .slsta precondition must have exactly one root state.");
    StemmedAutomaton<Symbol::Concrete> aut(std::move(input), program.bits, program.qubits);
    program.execute(aut);
    return aut.to_automaton();
}
