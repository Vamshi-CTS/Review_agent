"""
Structured C/C++ code review checklist — all 10 categories.
Used for both LLM prompting and reporting.
"""

C_CPP_CHECKLIST = {
    "1. Code Style & Formatting": {
        "indentation": {
            "priority": "High",
            "guidance": "Consistent indentation (4 spaces or tabs) throughout"
        },
        "naming_conventions": {
            "priority": "High",
            "guidance": "camelCase for functions/variables, PascalCase for classes, UPPER_CASE for constants"
        },
        "line_length": {
            "priority": "Medium",
            "guidance": "80-120 chars max; configure clang-format"
        },
        "trailing_whitespace": {
            "priority": "Low",
            "guidance": "No trailing whitespace; use editor lint on save"
        },
        "braces_style": {
            "priority": "Medium",
            "guidance": "K&R, Allman, or GNU — be consistent"
        },
        "file_headers": {
            "priority": "Medium",
            "guidance": "Doxygen comments for public APIs and file headers"
        }
    },
    "2. Memory Management": {
        "malloc_free_pair": {
            "priority": "Critical",
            "guidance": "Every malloc/new has corresponding free/delete"
        },
        "use_after_free": {
            "priority": "Critical",
            "guidance": "No dangling pointer access; set pointers to NULL after free"
        },
        "buffer_bounds": {
            "priority": "Critical",
            "guidance": "Array bounds validated; prefer std::array/std::vector over raw arrays"
        },
        "memory_leaks": {
            "priority": "Critical",
            "guidance": "No leaks on error paths; use RAII or goto-cleanup"
        },
        "smart_pointers": {
            "priority": "High",
            "guidance": "Use unique_ptr by default; shared_ptr only when ownership shared"
        },
        "large_stack_allocs": {
            "priority": "High",
            "guidance": "Avoid large local arrays; use heap for big buffers"
        },
        "null_deref": {
            "priority": "Critical",
            "guidance": "Check all pointer params before dereference"
        }
    },
    "3. Error Handling": {
        "return_value_check": {
            "priority": "Critical",
            "guidance": "Check return of fopen, malloc, socket, pthread_create etc."
        },
        "error_propagation": {
            "priority": "High",
            "guidance": "Consistent error mechanism per module (errno/exception/return code)"
        },
        "cleanup_on_error": {
            "priority": "Critical",
            "guidance": "Resource cleanup on all error paths (RAII or goto-cleanup in C)"
        },
        "silent_errors": {
            "priority": "Critical",
            "guidance": "Never silently swallow errors; at minimum log them"
        },
        "errno_check_timing": {
            "priority": "High",
            "guidance": "Check errno immediately after failed call"
        },
        "error_docs": {
            "priority": "Medium",
            "guidance": "Custom error codes documented in header"
        }
    },
    "4. Undefined & Implementation-Defined Behaviour": {
        "signed_overflow": {
            "priority": "Critical",
            "guidance": "No signed integer overflow; use checked arithmetic or unsigned"
        },
        "uninitialized_vars": {
            "priority": "Critical",
            "guidance": "No uninitialized variable reads; -Wall -Wuninitialized"
        },
        "out_of_bounds": {
            "priority": "Critical",
            "guidance": "No OOB array access; use std::array/span"
        },
        "strict_aliasing": {
            "priority": "High",
            "guidance": "No strict aliasing violations; use memcpy for type punning"
        },
        "null_pointer_arithmetic": {
            "priority": "Critical",
            "guidance": "Adding to NULL is UB even without dereference"
        },
        "shift_amount": {
            "priority": "High",
            "guidance": "Shift amounts must be < bit width"
        }
    },
    "5. Concurrency & Thread Safety": {
        "shared_data_mutex": {
            "priority": "Critical",
            "guidance": "Shared data protected by mutexes; document which protects what"
        },
        "data_races": {
            "priority": "Critical",
            "guidance": "No data races; run with TSan"
        },
        "lock_order": {
            "priority": "Critical",
            "guidance": "Consistent lock order to prevent deadlocks"
        },
        "atomic_memory_order": {
            "priority": "High",
            "guidance": "Use seq_cst by default; document any relaxed/acquire/release"
        },
        "cv_predicate_loop": {
            "priority": "High",
            "guidance": "Always loop on wait() for spurious wakeups"
        },
        "thread_lifecycle": {
            "priority": "High",
            "guidance": "Detached threads must not access destroyed state"
        },
        "toctou": {
            "priority": "High",
            "guidance": "No TOCTOU races; especially in filesystem operations"
        }
    },
    "6. Security": {
        "unsafe_functions": {
            "priority": "Critical",
            "guidance": "No gets/strcpy/sprintf; use snprintf/strncpy/strlcpy"
        },
        "input_validation": {
            "priority": "Critical",
            "guidance": "Validate and sanitize all user input"
        },
        "format_string": {
            "priority": "Critical",
            "guidance": "Format strings must be literals: printf(\"%s\", userInput)"
        },
        "integer_overflow_size": {
            "priority": "Critical",
            "guidance": "Check overflow in size calculations; common heap overflow source"
        },
        "path_traversal": {
            "priority": "High",
            "guidance": "Validate file paths with realpath() to prevent directory traversal"
        },
        "hardcoded_secrets": {
            "priority": "Critical",
            "guidance": "No hardcoded credentials; use env vars or secrets manager"
        },
        "custom_crypto": {
            "priority": "High",
            "guidance": "Use vetted crypto libraries only; never custom crypto"
        },
        "sensitive_zeroing": {
            "priority": "High",
            "guidance": "Zero sensitive data with explicit_bzero/SecureZeroMemory"
        }
    },
    "7. Performance": {
        "hot_path_allocs": {
            "priority": "High",
            "guidance": "Avoid allocations in hot paths; profile before optimizing"
        },
        "cache_friendly": {
            "priority": "Medium",
            "guidance": "Sequential > random memory access patterns"
        },
        "algorithmic_complexity": {
            "priority": "High",
            "guidance": "Document Big-O for non-trivial functions"
        },
        "busy_wait": {
            "priority": "High",
            "guidance": "No busy-wait loops; use cond vars or events"
        },
        "volatile_misuse": {
            "priority": "Medium",
            "guidance": "Don't defeat compiler optimization with volatile"
        },
        "inline_macro_justified": {
            "priority": "Low",
            "guidance": "Prefer constexpr/inline over macros"
        }
    },
    "8. Portability & Compatibility": {
        "type_sizes": {
            "priority": "High",
            "guidance": "Use stdint.h types (int32_t, uint64_t); int is not always 32-bit"
        },
        "endianness": {
            "priority": "High",
            "guidance": "Handle endianness explicitly with htonl/ntohl"
        },
        "platform_specific": {
            "priority": "Medium",
            "guidance": "Guard platform extensions with #ifdef _WIN32, __linux__"
        },
        "zero_warnings": {
            "priority": "High",
            "guidance": "Zero warnings at -Wall -Wextra; warnings are latent bugs"
        },
        "c_standard": {
            "priority": "Medium",
            "guidance": "Document C standard (C99/C11/C17) in build flags"
        },
        "struct_padding": {
            "priority": "High",
            "guidance": "Don't rely on struct padding; use __attribute__((packed)) carefully"
        }
    },
    "9. Testing & Coverage": {
        "unit_tests": {
            "priority": "High",
            "guidance": "New code has unit tests; > 80% line coverage"
        },
        "edge_cases": {
            "priority": "High",
            "guidance": "Test NULL, empty, max values, boundary conditions"
        },
        "ci_no_flakiness": {
            "priority": "Critical",
            "guidance": "No flaky tests; they hide real failures"
        },
        "no_dup_logic": {
            "priority": "Medium",
            "guidance": "Tests verify behavior, not implementation"
        },
        "accurate_mocks": {
            "priority": "Medium",
            "guidance": "Mocks must reflect real behavior"
        },
        "integration_tests": {
            "priority": "High",
            "guidance": "Integration tests for key workflows"
        }
    },
    "10. Documentation & Maintainability": {
        "public_api_docs": {
            "priority": "High",
            "guidance": "Doxygen for all public APIs (params, return, errors)"
        },
        "complex_algorithm_docs": {
            "priority": "High",
            "guidance": "Inline explanation for complex algorithms"
        },
        "todo_owner": {
            "priority": "Medium",
            "guidance": "TODOs have owner + ticket: // TODO(alice): JIRA-1234"
        },
        "no_dead_code": {
            "priority": "Medium",
            "guidance": "No dead/commented-out code; use version control"
        },
        "magic_numbers": {
            "priority": "Medium",
            "guidance": "Replace magic numbers with named constants"
        },
        "self_explanatory": {
            "priority": "Medium",
            "guidance": "Good naming reduces need for comments"
        },
        "backward_compat": {
            "priority": "High",
            "guidance": "Document breaking changes in CHANGELOG"
        }
    }
}

def get_flat_checklist() -> list:
    """Flatten checklist into a list of checkable items."""
    items = []
    for category, checks in C_CPP_CHECKLIST.items():
        for check_id, info in checks.items():
            items.append({
                "category": category,
                "check_id": check_id,
                "priority": info["priority"],
                "guidance": info["guidance"]
            })
    return items

def get_critical_checks() -> list:
    """Get only Critical/High priority checks for blocking."""
    return [
        item for item in get_flat_checklist()
        if item["priority"] in ("Critical", "High")
    ]

def format_for_prompt() -> str:
    """Format checklist for LLM context."""
    output = "# C/C++ Code Review Checklist\n\n"
    for category, checks in C_CPP_CHECKLIST.items():
        output += f"\n## {category}\n"
        for check_id, info in checks.items():
            output += f"- **[{info['priority']}] {check_id}**: {info['guidance']}\n"
    return output
