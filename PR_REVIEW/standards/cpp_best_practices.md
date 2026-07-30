# Modern C++ Best Practices

## Resource Management
- RAII is mandatory for all resources (memory, files, locks, sockets)
- Smart pointers: unique_ptr by default, shared_ptr only when needed
- Never use raw owning pointers
- Use std::make_unique / std::make_shared

## Type Safety
- Avoid C-style casts; use static_cast, const_cast, reinterpret_cast
- Prefer enum class over plain enum
- Use explicit for single-argument constructors
- Mark copy/move operations appropriately (= delete, = default)

## String Handling
- Use std::string for owned strings
- Use std::string_view for read-only parameters
- Never pass char* across API boundaries
- Use std::to_string for conversions

## Containers
- Choose the right container:
  - vector: default for sequences
  - map/set: ordered associative
  - unordered_map/unordered_set: fast lookup
  - array: fixed-size known at compile time
  - span: non-owning view over contiguous data
- Reserve capacity when size is known
- Use emplace operations over push/insert

## Error Handling
- Use exceptions for exceptional cases
- noexcept for functions that don't throw
- Custom error types via std::error_code or std::expected (C++23)
- Never throw from destructors

## Concurrency
- std::thread + std::jthread (C++20)
- std::mutex, std::shared_mutex, std::scoped_lock
- std::atomic with explicit memory order
- std::condition_variable with predicate loops
- Avoid shared mutable state when possible

## Performance
- Profile before optimizing
- Use const to enable compiler optimizations
- Move semantics for expensive-to-copy objects
- Avoid unnecessary copies (pass by const ref, use &&)
- Consider cache locality

## Compile-Time
- constexpr for compile-time computation
- static_assert for compile-time checks
- if constexpr for compile-time branching
- Concepts (C++20) for template constraints
