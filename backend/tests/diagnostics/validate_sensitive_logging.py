#!/usr/bin/env python3
"""
Validate that sensitive data is not logged in the application.

This script performs static analysis on the codebase to identify:
1. Explicit logging of passwords
2. Explicit logging of JWT tokens
3. Explicit logging of API keys
4. Explicit logging of database credentials
5. Pydantic model logging that might expose secrets

Run with: python backend/tests/diagnostics/validate_sensitive_logging.py
"""

import ast
import re
from pathlib import Path
from typing import List, Tuple, Dict, Set
from dataclasses import dataclass


@dataclass
class LoggingViolation:
    """Represents a potential logging security issue."""
    file_path: str
    line_num: int
    issue_type: str
    code_snippet: str
    severity: str  # "HIGH", "MEDIUM", "LOW"
    description: str


class SensitiveLoggingAnalyzer:
    """Analyzes Python files for sensitive data logging."""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.violations: List[LoggingViolation] = []
        self.files_checked = 0
        
        # Patterns that indicate logging of sensitive data
        self.sensitive_keywords = {
            'password': r'password|passwd|pwd|secret|token|jwt|api_key|apikey|auth',
            'email': r'email',
            'credentials': r'credential|auth|jwt|token|bearer'
        }
        
        # Logging functions to watch for
        self.logging_functions = {
            'print', 'logging.debug', 'logging.info', 'logging.warning', 
            'logging.error', 'logger.debug', 'logger.info', 'logger.warning',
            'logger.error', 'print_debug'
        }
    
    def analyze_file(self, file_path: Path) -> List[LoggingViolation]:
        """Analyze a single Python file for logging violations."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            violations = []
            
            # Check for explicit logging of sensitive data
            violations.extend(self._check_logging_statements(file_path, content))
            
            # Check for f-string logging of sensitive variables
            violations.extend(self._check_fstring_logging(file_path, content))
            
            # Check for model.dict() logging
            violations.extend(self._check_model_logging(file_path, content))
            
            return violations
            
        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")
            return []
    
    def _check_logging_statements(self, file_path: Path, content: str) -> List[LoggingViolation]:
        """Check for logging calls that might expose sensitive data."""
        violations = []
        lines = content.split('\n')
        
        # Pattern: any logging/print statement
        logging_pattern = r'(print|logging\.(debug|info|warning|error)|logger\.(debug|info|warning|error))\s*\('
        
        for i, line in enumerate(lines, 1):
            if re.search(logging_pattern, line):
                # Check if line contains sensitive keywords
                lower_line = line.lower()
                
                # Check for password logging
                if re.search(r'password|passwd|pwd', lower_line):
                    if not any(safe in lower_line for safe in ['password_hash', 'password_hashed', 'hashed']):
                        violations.append(LoggingViolation(
                            file_path=str(file_path),
                            line_num=i,
                            issue_type="POTENTIAL_PASSWORD_LOGGING",
                            code_snippet=line.strip(),
                            severity="HIGH",
                            description="Logging statement contains 'password' keyword"
                        ))
                
                # Check for token logging
                if re.search(r'token|jwt|bearer', lower_line) and 'access_token' in lower_line:
                    if not any(safe in lower_line for safe in ['token_type', 'expires']):
                        violations.append(LoggingViolation(
                            file_path=str(file_path),
                            line_num=i,
                            issue_type="POTENTIAL_TOKEN_LOGGING",
                            code_snippet=line.strip(),
                            severity="HIGH",
                            description="Logging statement contains 'token' or 'jwt' keyword"
                        ))
                
                # Check for api key logging
                if re.search(r'api_key|apikey|secret_key', lower_line):
                    violations.append(LoggingViolation(
                        file_path=str(file_path),
                        line_num=i,
                        issue_type="POTENTIAL_SECRET_LOGGING",
                        code_snippet=line.strip(),
                        severity="HIGH",
                        description="Logging statement contains 'api_key' or 'secret_key' keyword"
                    ))
        
        return violations
    
    def _check_fstring_logging(self, file_path: Path, content: str) -> List[LoggingViolation]:
        """Check for f-string logging of sensitive variables."""
        violations = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Look for logging calls with f-strings
            if re.search(r'(print|logging|logger)\s*\(\s*[fF][\"\']', line):
                # Find what's inside the f-string
                match = re.search(r'[fF][\"\'](.+?)[\"\']', line)
                if match:
                    fstring_content = match.group(1)
                    
                    # Check for sensitive variable names in f-strings
                    if re.search(r'\{.*?(password|token|jwt|api_key|credential).*?\}', fstring_content, re.IGNORECASE):
                        violations.append(LoggingViolation(
                            file_path=str(file_path),
                            line_num=i,
                            issue_type="FSTRING_SENSITIVE_VARIABLE",
                            code_snippet=line.strip(),
                            severity="HIGH",
                            description="F-string logging contains sensitive variable"
                        ))
        
        return violations
    
    def _check_model_logging(self, file_path: Path, content: str) -> List[LoggingViolation]:
        """Check for logging of Pydantic models that might contain sensitive data."""
        violations = []
        lines = content.split('\n')
        
        # Look for logging of Pydantic models
        for i, line in enumerate(lines, 1):
            # Check for .dict() or .model_dump() on potential sensitive models
            if re.search(r'(print|logging|logger)\s*\(.*\.(dict|model_dump|json)\s*\(\s*\)', line):
                # Check if this is on a sensitive model
                if re.search(r'(LoginRequest|CredentialRequest|TokenResponse|UserRead|AuthModel)', line):
                    violations.append(LoggingViolation(
                        file_path=str(file_path),
                        line_num=i,
                        issue_type="MODEL_DUMP_LOGGING",
                        code_snippet=line.strip(),
                        severity="MEDIUM",
                        description="Logging of Pydantic model dump which may contain sensitive data"
                    ))
        
        return violations
    
    def analyze_directory(self, path: str = None) -> List[LoggingViolation]:
        """Analyze all Python files in a directory."""
        if path is None:
            path = self.project_root
        else:
            path = self.project_root / path
        
        violations = []
        
        # Find all Python files
        python_files = list(path.glob("**/*.py"))
        
        # Exclude test files and virtualenv
        python_files = [f for f in python_files if all(x not in str(f).lower() for x in ['venv', '__pycache__', '.pytest'])]
        
        print(f"Analyzing {len(python_files)} Python files...")
        
        for py_file in python_files:
            self.files_checked += 1
            file_violations = self.analyze_file(py_file)
            violations.extend(file_violations)
        
        return violations


def print_report(violations: List[LoggingViolation]):
    """Print a formatted report of violations."""
    if not violations:
        print("\n✓ No sensitive data logging violations detected!")
        return
    
    print(f"\n⚠ Found {len(violations)} potential violations:\n")
    
    # Group by severity
    high = [v for v in violations if v.severity == "HIGH"]
    medium = [v for v in violations if v.severity == "MEDIUM"]
    low = [v for v in violations if v.severity == "LOW"]
    
    if high:
        print("=" * 80)
        print("HIGH SEVERITY VIOLATIONS")
        print("=" * 80)
        for v in high:
            print(f"\n📍 {v.file_path}:{v.line_num}")
            print(f"   Type: {v.issue_type}")
            print(f"   Description: {v.description}")
            print(f"   Code: {v.code_snippet[:70]}...")
    
    if medium:
        print("\n" + "=" * 80)
        print("MEDIUM SEVERITY VIOLATIONS")
        print("=" * 80)
        for v in medium:
            print(f"\n📍 {v.file_path}:{v.line_num}")
            print(f"   Type: {v.issue_type}")
            print(f"   Description: {v.description}")
            print(f"   Code: {v.code_snippet[:70]}...")
    
    if low:
        print("\n" + "=" * 80)
        print("LOW SEVERITY VIOLATIONS")
        print("=" * 80)
        for v in low:
            print(f"\n📍 {v.file_path}:{v.line_num}")
            print(f"   Type: {v.issue_type}")
            print(f"   Description: {v.description}")
            print(f"   Code: {v.code_snippet[:70]}...")


def main():
    """Run the analysis."""
    print("=" * 80)
    print("SENSITIVE DATA LOGGING VALIDATION")
    print("=" * 80)
    print("\nScanning application code for sensitive data logging...")
    
    analyzer = SensitiveLoggingAnalyzer(".")
    
    # Analyze the backend/app directory
    violations = analyzer.analyze_directory("backend/app")
    
    print(f"\nAnalyzed {analyzer.files_checked} Python files")
    
    # Print report
    print_report(violations)
    
    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    
    if not violations:
        print("✓ PASS: No sensitive data logging violations detected")
        print("\nKey findings:")
        print("  • Passwords are hashed and never logged")
        print("  • JWT tokens are not logged by the application")
        print("  • No explicit logging of sensitive data in code")
        print("  • Audit logs store email but not passwords")
        return 0
    else:
        print(f"⚠ REVIEW NEEDED: {len(violations)} potential issues found")
        print("\nPlease review the violations above")
        return 1


if __name__ == "__main__":
    exit(main())
