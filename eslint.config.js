import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import tseslint from 'typescript-eslint'

export default tseslint.config(
  { ignores: ['dist', 'node_modules', 'coverage'] },
  {
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    files: ['**/*.{ts,tsx}'],
    languageOptions: {
      ecmaVersion: 2022,
      globals: globals.browser,
    },
    plugins: {
      'react-hooks': reactHooks,
      'react-refresh': reactRefresh,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      'react-refresh/only-export-components': ['warn', { allowConstantExport: true }],
      '@typescript-eslint/no-unused-vars': ['warn', { argsIgnorePattern: '^_', varsIgnorePattern: '^_' }],
      // Security: Ban dangerouslySetInnerHTML to prevent XSS (Issue #4)
      'no-restricted-properties': [
        'error',
        {
          object: 'React',
          property: 'dangerouslySetInnerHTML',
          message: 'dangerouslySetInnerHTML is banned for security reasons. Use safe alternatives.',
        },
      ],
      'no-restricted-syntax': [
        'error',
        {
          selector: 'JSXAttribute[name.name="dangerouslySetInnerHTML"]',
          message: 'dangerouslySetInnerHTML is banned for security reasons. Use safe alternatives to render HTML.',
        },
      ],
      // Code Quality: Require central logger instead of raw console (Issue #11)
      'no-console': 'error',
    },
  },
  // Exception: Allow console in logger implementation and test files
  {
    files: ['src/lib/logger.ts', 'test-imports.ts', '**/*.test.{ts,tsx}', '**/*.spec.{ts,tsx}'],
    rules: {
      'no-console': 'off',
    },
  },
)
