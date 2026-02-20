"""
Autonomous CI/CD Healing Agent Backend
RIFT 2026 Hackathon - AI/ML Track
"""

import os
import json
import tempfile
import subprocess
import shutil
from datetime import datetime, timedelta
from pathlib import Path
import traceback
import re

from flask import Flask, request, jsonify
from flask_cors import CORS
import git

app = Flask(__name__)
CORS(app)

# Configuration
MAX_ITERATIONS = 5
RESULTS_DIR = Path("./results")
RESULTS_DIR.mkdir(exist_ok=True)


class CIDDHealer:
    """Autonomous CI/CD Healing Agent"""
    
    def __init__(self, repo_url, team_name, leader_name):
        self.repo_url = repo_url
        self.team_name = team_name
        self.leader_name = leader_name
        self.branch_name = self._generate_branch_name()
        self.start_time = datetime.now()
        self.iterations = 0
        self.fixes = []
        self.timeline = []
        self.total_failures = 0
        self.repo_dir = None
        
    def _generate_branch_name(self):
        """Generate branch name in RIFT format: TEAM_NAME_LEADER_NAME_AI_Fix"""
        team = self.team_name.upper().replace(" ", "_")
        leader = self.leader_name.upper().replace(" ", "_")
        return f"{team}_{leader}_AI_Fix"
    
    def run(self):
        """Execute the complete healing workflow"""
        try:
            # Step 1: Clone repository
            print(f"Cloning repository: {self.repo_url}")
            self.repo_dir = self._clone_repo()
            
            # Step 2: Discover and run tests
            print("Discovering test files...")
            test_files = self._find_test_files()
            
            if not test_files:
                print("No test files found. Returning empty results.")
                return self._generate_results(status="PASSED", failures=0)
            
            # Step 3: Run tests and identify failures
            print("Running tests...")
            failures = self._run_tests(test_files)
            self.total_failures = len(failures)
            
            if not failures:
                print("All tests passed on first run!")
                return self._generate_results(status="PASSED", failures=0)
            
            # Step 4: Iteratively fix issues
            print(f"Found {self.total_failures} failures. Starting healing iterations...")
            fixed_count = 0
            
            for iteration in range(1, MAX_ITERATIONS + 1):
                print(f"\n--- Iteration {iteration}/{MAX_ITERATIONS} ---")
                self.iterations = iteration
                
                # Attempt to fix issues
                for failure in failures:
                    fix = self._analyze_and_fix(failure, iteration)
                    if fix:
                        self.fixes.append(fix)
                        fixed_count += 1
                
                # Re-run tests
                test_result = self._run_tests(test_files)
                status = "PASSED" if not test_result else "FAILED"
                
                self.timeline.append({
                    "timestamp": datetime.now().isoformat(),
                    "status": status,
                    "iteration": iteration
                })
                
                if not test_result:
                    print(f"All tests passed at iteration {iteration}!")
                    return self._generate_results(status="PASSED", failures=self.total_failures)
                
                failures = test_result
            
            # If we're here, not all tests passed
            print(f"Max iterations ({MAX_ITERATIONS}) reached. Tests still failing.")
            return self._generate_results(status="FAILED", failures=len(failures))
            
        except Exception as e:
            print(f"Error during healing: {e}")
            traceback.print_exc()
            return self._generate_results(status="ERROR", failures=self.total_failures)
        finally:
            # Cleanup
            if self.repo_dir and os.path.exists(self.repo_dir):
                shutil.rmtree(self.repo_dir)
    
    def _clone_repo(self):
        """Clone the GitHub repository"""
        temp_dir = tempfile.mkdtemp()
        try:
            git.Repo.clone_from(self.repo_url, temp_dir)
            return temp_dir
        except Exception as e:
            print(f"Failed to clone repository: {e}")
            raise
    
    def _find_test_files(self):
        """Find all test files in the repository"""
        test_files = []
        patterns = [
            "**/test_*.py",
            "**/*_test.py",
            "**/tests/**/*.py",
            "**/test.js",
            "**/test.jsx",
            "**/*.test.js",
            "**/*.test.jsx",
            "**/__tests__/**/*.js",
        ]
        
        for pattern in patterns:
            matches = list(Path(self.repo_dir).glob(pattern))
            test_files.extend(matches)
        
        return list(set(test_files))  # Remove duplicates
    
    def _run_tests(self, test_files):
        """Run tests and return failures"""
        failures = []
        
        for test_file in test_files:
            try:
                if test_file.suffix == ".py":
                    result = subprocess.run(
                        ["python", "-m", "pytest", str(test_file), "-v"],
                        cwd=self.repo_dir,
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                else:
                    # For JS/some other tests
                    result = subprocess.run(
                        ["npm", "test"],
                        cwd=self.repo_dir,
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                
                if result.returncode != 0:
                    failures.append({
                        "file": str(test_file.relative_to(self.repo_dir)),
                        "output": result.stdout + result.stderr,
                        "type": "TEST_FAILURE"
                    })
            except subprocess.TimeoutExpired:
                failures.append({
                    "file": str(test_file),
                    "output": "Test execution timeout",
                    "type": "TIMEOUT"
                })
            except Exception as e:
                print(f"Error running test {test_file}: {e}")
        
        return failures
    
    def _analyze_and_fix(self, failure, iteration):
        """Analyze a failure and generate a fix"""
        fix_result = None
        
        try:
            # Parse error output for common patterns
            output = failure.get("output", "")
            file_match = re.search(r"File \"([^\"]+)\"", output)
            line_match = re.search(r"[Ll]ine (\d+)", output)
            
            if not file_match:
                return None
            
            file_path = file_match.group(1)
            line_num = line_match.group(1) if line_match else "1"
            
            # Determine bug type from error message
            bug_type = self._classify_error(output)
            
            # Attempt to fix
            fixed = False
            commit_message = ""
            
            if "SyntaxError" in output or "Syntax" in output:
                fixed, commit_message = self._fix_syntax_error(file_path, output)
            elif "ImportError" in output or "ModuleNotFoundError" in output:
                fixed, commit_message = self._fix_import_error(file_path, output)
            elif "undefined" in output.lower() or "not defined" in output.lower():
                fixed, commit_message = self._fix_undefined_reference(file_path, output)
            elif "TypeError" in output or "Type" in output:
                fixed, commit_message = self._fix_type_error(file_path, output)
            else:
                # Generic fix
                fixed, commit_message = self._fix_generic_issue(file_path, output)
            
            if fixed:
                fix_result = {
                    "file": file_path,
                    "bug_type": bug_type,
                    "line": int(line_num),
                    "commit_message": commit_message or f"Fix {bug_type} in iteration {iteration}",
                    "status": "Fixed"
                }
                
                # Create commit
                self._create_commit(fix_result)
        
        except Exception as e:
            print(f"Error analyzing failure: {e}")
        
        return fix_result
    
    def _classify_error(self, output):
        """Classify error type from output"""
        error_keywords = {
            "SyntaxError": "SYNTAX",
            "TypeError": "TYPE_ERROR",
            "NameError": "IMPORT",
            "undefined": "LOGIC",
            "AssertionError": "LOGIC",
            "ImportError": "IMPORT",
            "indent": "INDENTATION"
        }
        
        for keyword, error_type in error_keywords.items():
            if keyword in output:
                return error_type
        
        # Check for linting issues
        if "E" in output or "W" in output:
            return "LINTING"
        
        return "LOGIC"
    
    def _fix_syntax_error(self, file_path, output):
        """Attempt to fix syntax errors"""
        try:
            full_path = Path(self.repo_dir) / file_path
            if not full_path.exists():
                return False, ""
            
            content = full_path.read_text()
            
            # Common syntax fixes
            if "missing" in output.lower() and "colon" in output.lower():
                content = re.sub(r'(def\s+\w+\([^)]*\))\s*:', r'\1:', content)
                content = re.sub(r'(if\s+[^:]+)(?<!:)\s*$', r'\1:', content, flags=re.MULTILINE)
            
            full_path.write_text(content)
            return True, "Fix syntax error"
        except Exception as e:
            print(f"Error fixing syntax: {e}")
            return False, ""
    
    def _fix_import_error(self, file_path, output):
        """Attempt to fix import errors"""
        try:
            full_path = Path(self.repo_dir) / file_path
            if not full_path.exists():
                return False, ""
            
            content = full_path.read_text()
            
            # Remove unused imports
            lines = content.split('\n')
            cleaned_lines = [line for line in lines if not (line.strip().startswith('import') and 'unused' in output.lower())]
            
            if len(cleaned_lines) < len(lines):
                full_path.write_text('\n'.join(cleaned_lines))
                return True, "Remove unused imports"
            
            return False, ""
        except Exception as e:
            print(f"Error fixing imports: {e}")
            return False, ""
    
    def _fix_undefined_reference(self, file_path, output):
        """Attempt to fix undefined references"""
        # This is more complex and usually requires actual analysis
        return False, "Undefined reference fix requires manual review"
    
    def _fix_type_error(self, file_path, output):
        """Attempt to fix type errors"""
        return False, "Type error fix requires code analysis"
    
    def _fix_generic_issue(self, file_path, output):
        """Generic issue fixing"""
        return False, "Generic issue detected"
    
    def _create_commit(self, fix):
        """Create a git commit with the fix"""
        try:
            repo = git.Repo(self.repo_dir)
            
            # Stage changes
            repo.index.add([fix["file"]])
            
            # Commit with [AI-AGENT] prefix
            commit_msg = f"[AI-AGENT] {fix['commit_message']}"
            repo.index.commit(commit_msg)
            
            print(f"Committed: {commit_msg}")
        except Exception as e:
            print(f"Error creating commit: {e}")
    
    def _generate_results(self, status, failures):
        """Generate final results"""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        
        results = {
            "repository": self.repo_url,
            "repo_url": self.repo_url,
            "team_name": self.team_name,
            "leader_name": self.leader_name,
            "branch_name": self.branch_name,
            "total_failures": failures,
            "total_fixes": len(self.fixes),
            "fixes_applied": len(self.fixes),
            "final_status": status,
            "total_time": int(duration),
            "total_commits": len(self.fixes),
            "iterations": self.iterations,
            "fixes": self.fixes,
            "timeline": self.timeline,
            "speed_bonus": 10 if duration < 300 else 0,
            "efficiency_penalty": max(0, (len(self.fixes) - 20) * 2),
        }
        
        # Calculate final score
        base_score = 100
        results["final_score"] = base_score + results["speed_bonus"] - results["efficiency_penalty"]
        
        return results


@app.route("/api/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok", "message": "Agent API is running"})


@app.route("/api/run-agent", methods=["POST"])
def run_agent():
    """Endpoint to run the CI/CD healing agent"""
    try:
        data = request.json
        
        if not data.get("repo_url"):
            return jsonify({"error": "Missing repo_url"}), 400
        
        if not data.get("team_name"):
            return jsonify({"error": "Missing team_name"}), 400
        
        if not data.get("leader_name"):
            return jsonify({"error": "Missing leader_name"}), 400
        
        # Run the agent
        healer = CIDDHealer(
            repo_url=data["repo_url"],
            team_name=data["team_name"],
            leader_name=data["leader_name"]
        )
        
        results = healer.run()
        
        # Save results to file
        results_file = RESULTS_DIR / f"results_{int(datetime.now().timestamp())}.json"
        with open(results_file, "w") as f:
            json.dump(results, f, indent=2)
        
        return jsonify(results)
    
    except Exception as e:
        print(f"Error in run_agent: {e}")
        traceback.print_exc()
        return jsonify({
            "error": str(e),
            "status": "ERROR"
        }), 500


@app.route("/api/results", methods=["GET"])
def get_results():
    """Get all results"""
    try:
        results = []
        for result_file in sorted(RESULTS_DIR.glob("*.json"), reverse=True)[:10]:
            with open(result_file) as f:
                results.append(json.load(f))
        return jsonify(results)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000, host="0.0.0.0")
