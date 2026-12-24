#ifndef AUTOQ_STEMMED_HH
#define AUTOQ_STEMMED_HH

#include <functional>
#include <chrono>
#include <memory>
#include <string_view>
#include "autoq/aut_description.hh"

namespace AUTOQ {

// The transition format used by inclusion stores internal labels as integers.
// Reserve two labels outside the positive qubit indices for the unary alphabet.
constexpr int stem_label(bool value) { return value ? -1 : -2; }

struct StemmedSize {
    size_t states = 0;
    size_t transitions = 0;
};

using StemmedSizeReporter = std::function<void(std::string_view, StemmedSize)>;
enum class StemmedBinary { Copy, And, Or, Xor };

template <typename Symbol>
class StemmedAutomaton {
public:
    using Quantum = Automata<Symbol>;

    StemmedAutomaton(Quantum graph, size_t classical_bits, int qubits);
    StemmedAutomaton restrict_bit(size_t bit, bool value) const;
    void set_bit(size_t bit, bool value);
    void not_bit(size_t bit);
    void apply_downward(StemmedBinary operation, const std::vector<size_t>& sources, size_t destination);
    void xor_downward(size_t source, size_t destination);
    void forget();
    size_t classical_bits() const { return stem_.size(); }
    void join(StemmedAutomaton other);
    void measure_into(size_t bit, int qubit);
    void apply_gate(const std::string& gate, const QasmRegexes& regexes,
                    const std::vector<int>& qubit_permutation);
    StemmedSize size() const;
    Quantum to_automaton() const;
    bool included_in(const StemmedAutomaton& post, const StemmedSizeReporter& report = {},
                     InclusionMode mode = InclusionMode::SameColorSequence) const;

private:
    struct Edge {
        bool value;
        typename Quantum::Tag colors;
        size_t child;
        auto operator<=>(const Edge&) const = default;
    };
    using Layer = std::vector<std::vector<Edge>>;
    struct TailNode;
    using Tail = std::shared_ptr<const TailNode>;
    struct TailPool;

    // Every state in the first layer is a root. The last layer points to
    // roots in a shared, immutable quantum DAG.
    std::vector<Layer> stem_;
    std::vector<Tail> tails_;
    int qubits_;
    std::set<std::string> vars_;
    std::string constraints_;

    void apply_quantum(const std::function<void(Quantum&)>& operation);
    void trim();
    size_t stem_state_count() const;
    void reduce_stem();
    Quantum empty_quantum_graph() const;
};

struct StemmedVerification {
    int qubits;
    int quantum_statements;
    bool included;
    std::chrono::nanoseconds gate_time{};
    std::chrono::nanoseconds measurement_time{};
};

StemmedVerification verify_stemmed_program(const std::string& pre, const std::string& circuit,
                                           const std::string& post, const StemmedSizeReporter& report = {});

ConcreteAutomata execute_concrete_stemmed_program(const std::string& pre, const std::string& circuit);

} // namespace AUTOQ

#endif
