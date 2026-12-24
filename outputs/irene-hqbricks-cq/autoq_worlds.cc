#include <cstdint>
#include <iostream>
#include <optional>
#include <stdexcept>
#include "autoq/stemmed.hh"

namespace {
using Automaton = AUTOQ::ConcreteAutomata;
using State = Automaton::State;

struct Rule {
    const Automaton::SymbolTag* label = nullptr;
    const Automaton::StateVector* children = nullptr;
};

class WorldWriter {
public:
    explicit WorldWriter(const Automaton& graph) : rules_(graph.stateNum), cache_(graph.stateNum) {
        for (const auto& [label, sources] : graph.transitions) {
            for (const auto& [source, targets] : sources) {
                if (label.tag() != 1 || targets.size() != 1 || rules_.at(source).label)
                    throw std::runtime_error("Expected one deterministic color in the experiment output.");
                rules_[source] = {&label, &*targets.begin()};
            }
        }
    }

    void write(State state) {
        std::string bits;
        while (rules_.at(state).children && rules_.at(state).children->size() == 1) {
            const auto& rule = rules_.at(state);
            bits.push_back(rule.label->symbol().qubit() == AUTOQ::stem_label(true) ? '1' : '0');
            state = rule.children->front();
        }
        std::cout << "W " << (bits.empty() ? "-" : bits) << '\n';
        for (const auto& [index, amplitude] : amplitudes(state).values) {
            std::cout << "A " << index;
            for (const auto& coordinate : *amplitude)
                std::cout << ' ' << coordinate;
            std::cout << '\n';
        }
    }

private:
    std::vector<Rule> rules_;

    using Amplitude = AUTOQ::Complex::Complex;
    struct SparseVector {
        std::uint64_t dimension = 1;
        std::vector<std::pair<std::uint64_t, const Amplitude*>> values;
    };
    std::vector<std::optional<SparseVector>> cache_;

    const SparseVector& amplitudes(State state) {
        if (cache_.at(state))
            return *cache_[state];
        const auto& rule = rules_.at(state);
        if (!rule.label)
            throw std::runtime_error("Missing transition in the experiment output.");
        const auto& children = *rule.children;
        SparseVector vector;
        if (children.empty()) {
            const auto& amplitude = rule.label->symbol().complex;
            if (!amplitude.isZero())
                vector.values.emplace_back(0, &amplitude);
        } else {
            if (children.size() != 2)
                throw std::runtime_error("Expected a binary quantum transition.");
            const auto& left = amplitudes(children[0]);
            const auto& right = amplitudes(children[1]);
            vector.dimension = left.dimension + right.dimension;
            vector.values = left.values;
            for (const auto& [index, amplitude] : right.values)
                vector.values.emplace_back(index + left.dimension, amplitude);
        }
        return cache_[state].emplace(std::move(vector));
    }
};
}

int main(int argc, char** argv) {
    if (argc != 3)
        return 2;
    try {
        const auto graph = AUTOQ::execute_concrete_stemmed_program(argv[1], argv[2]);
        WorldWriter writer(graph);
        for (const auto root : graph.finalStates)
            writer.write(root);
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
