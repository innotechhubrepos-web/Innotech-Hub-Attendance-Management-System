import '@testing-library/jest-dom'

// jsdom ships no IndexedDB implementation. Without this polyfill the entire
// offline-evidence layer — the most data-loss-prone code in the app — could
// only be "verified manually", which is not verification. fake-indexeddb
// provides a spec-compliant in-memory implementation so those suites run for
// real in CI.
import 'fake-indexeddb/auto'
