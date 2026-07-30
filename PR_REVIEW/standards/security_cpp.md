# C/C++ Security Guidelines (OWASP + CWE)

## Input Validation (CWE-20)
- Validate all external input (network, file, user, env)
- Whitelist allowed characters; reject everything else
- Use std::from_chars for numeric parsing (no exceptions)
- Sanitize file paths to prevent directory traversal

## Buffer Overflows (CWE-120, CWE-121, CWE-122)
- Use std::array, std::vector, std::span — never raw arrays
- Replace strcpy/strcat/sprintf with safe alternatives
- Always check buffer bounds before writes
- Use _snprintf_s, strncpy_s, strlcpy

## Format String (CWE-134)
- Format strings must be literals
- printf("%s", user_input) NOT printf(user_input)
- Never pass user data as format string

## Integer Overflow (CWE-190)
- Check overflow in size calculations
- Use __builtin_mul_overflow or SafeInt
- Prefer unsigned for sizes; signed for arithmetic

## Use After Free (CWE-416)
- Set pointers to nullptr after delete
- Use weak_ptr to break cycles
- Avoid manual lifetime management; use RAII

## Null Pointer Dereference (CWE-476)
- Check all pointer parameters before use
- Use references when null is invalid
- Use std::optional for nullable values

## Hardcoded Secrets (CWE-798)
- Use environment variables
- Use secrets manager (AWS Secrets Manager, Vault)
- Never commit credentials to source control
- Scan repos with tools like git-secrets, truffleHog

## Race Conditions (CWE-362)
- Protect all shared data with mutexes
- Document lock ordering
- Use thread sanitizer (TSan) in CI
- Avoid TOCTOU patterns (check-then-use)

## Insecure Cryptography (CWE-327, CWE-330)
- Use vetted libraries: OpenSSL, libsodium, BoringSSL
- Never implement custom crypto
- Use modern algorithms: AES-GCM, ChaCha20-Poly1305
- Use CSPRNG for security-sensitive randomness (getrandom, /dev/urandom)

## Resource Management (CWE-400, CWE-770)
- Limit allocations in untrusted contexts
- Set max file sizes, max string lengths
- Use bounded loops and recursion
- Implement rate limiting for network services

## Error Handling (CWE-754)
- Check all return values
- Log errors with context
- Don't leak sensitive data in error messages
- Use appropriate logging levels

## Command Injection (CWE-78)
- Avoid system(), exec() with user input
- Use execve with explicit argv
- Validate and whitelist all command arguments
- Use posix_spawn with controlled environment

## SQL Injection (CWE-89)
- Use parameterized queries
- Use prepared statements
- Validate input even with ORM
- Use least-privilege database accounts

## Path Traversal (CWE-22)
- Resolve to canonical path with realpath()
- Check path is within allowed directory
- Reject paths with .., symlinks outside allowed dirs
- Use chroot or containers for isolation
