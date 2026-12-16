// Offline character-level probe for llama.cpp b13072 only. No model or sampling.
#include "json.h"
#include "llama-grammar.h"
#include <algorithm>
#include <iostream>
#include <memory>
#include <string>

std::string json_schema_to_grammar(const common_json &, bool);

int main() {
    std::string schema;
    if (!std::getline(std::cin, schema)) return 2;
    const auto rules = json_schema_to_grammar(common_json::parse(schema), false);
    std::cerr << rules << '\n';
    std::string line;
    while (std::getline(std::cin, line)) {
        std::unique_ptr<llama_grammar, decltype(&llama_grammar_free_impl)> grammar(
            llama_grammar_init_impl(nullptr, rules.c_str(), "root", false, nullptr, 0, nullptr, 0),
            llama_grammar_free_impl);
        if (!grammar) return 3;
        auto &stacks = llama_grammar_get_stacks(grammar.get());
        // Each candidate is a JSON-encoded ASCII string, including escaped newlines.
        const auto text = common_json::parse(line).get<std::string>();
        for (unsigned char c : text) {
            if (c >= 128) return 4;
            if (stacks.empty()) break;
            llama_grammar_accept(grammar.get(), c);
        }
        bool complete = std::any_of(stacks.begin(), stacks.end(),
                                    [](const auto &s) { return s.empty(); });
        std::cout << (complete ? "complete" : stacks.empty() ? "rejected" : "prefix") << '\n';
    }
}
