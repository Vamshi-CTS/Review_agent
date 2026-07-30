# C/C++ Engineering Quality Standards

## Memory Safety (CRITICAL)
- Every malloc/new MUST have corresponding free/delete
- Always check pointer for NULL before dereference
- Prefer std::unique_ptr over raw new/delete
- Set pointers to nullptr after delete
- Use std::array, std::vector, std::span instead of raw arrays
- No large stack allocations (>1MB) — use heap

## Security (CRITICAL)
- NEVER use: gets, strcpy, strcat, sprintf, scanf(%s)
- USE: fgets, strncpy/strlcpy, snprintf
- Format strings MUST be literals: printf("%s", userInput)
- Validate ALL user input
- No hardcoded secrets — use environment variables
- Use vetted crypto libraries (OpenSSL, libsodium)
- Zero sensitive data with explicit_bzero() / SecureZeroMemory()
- Check integer overflow in size calculations: n * sizeof(T)

## Undefined Behavior (CRITICAL)
- No signed integer overflow
- No uninitialized variable reads
- No out-of-bounds array access
- No null pointer arithmetic (even without dereference)
- No strict aliasing violations (use memcpy for type punning)
- Shift amounts must be 0 to width-1

## Error Handling (CRITICAL)
- Check return of: fopen, malloc, socket, pthread_create, read, write
- No silent error swallowing — log at minimum
- Cleanup resources on ALL error paths
- Use RAII (C++) or goto-cleanup (C) pattern
- Check errno immediately after failed syscall

## Concurrency (CRITICAL)
- Shared data protected by mutexes
- No data races (verify with TSan)
- Consistent lock order (document hierarchy)
- Always loop on condition_variable::wait() with predicate
- Thread lifecycle: join or detach before destruction
- No TOCTOU races (use fstatat, not stat+open)

## Performance
- Avoid allocations in hot paths
- Pass large objects by const reference
- Use move semantics (std::move) for ownership transfer
- Reserve vector capacity when size is known
- Prefer emplace_back over push_back

## Modern C++ Best Practices
- Use auto when type is obvious
- Use nullptr, not NULL or 0
- Use range-based for loops
- Use std::optional, std::variant over sentinel values
- Use std::string_view for read-only string params
- Mark functions noexcept when they don't throw
- Use constexpr for compile-time computation

## Testing Requirements
- Unit tests for all new public functions
- Test edge cases: NULL, empty, max values
- No flaky tests in CI
- Use GoogleTest, Catch2, or doctest
- Mock external dependencies
