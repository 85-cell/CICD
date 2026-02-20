# Autonomous CI/CD Healing Agent - Backend

Backend API server for the RIFT 2026 Hackathon autonomous CI/CD healing agent.

## Features

- **Repository Analysis**: Clones and analyzes GitHub repositories
- **Test Discovery**: Finds all test files automatically
- **Iterative Healing**: Attempts to fix failures up to 5 times
- **Git Integration**: Creates commits with `[AI-AGENT]` prefix
- **Multi-Language Support**: Handles Python and JavaScript tests
- **Error Classification**: Identifies bug types (SYNTAX, LOGIC, IMPORT, TYPE_ERROR, LINTING, INDENTATION)

## Installation

### Prerequisites

- Python 3.8+
- pip
- git
- Node.js (for JavaScript test environments)

### Setup

1. **Clone or navigate to the backend directory**

   ```bash
   cd backend
   ```

2. **Create a virtual environment**

   ```bash
   python -m venv venv
   source venv/Scripts/activate  # On Windows
   # or
   source venv/bin/activate     # On macOS/Linux
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   # Edit .env file with your settings
   # FLASK_ENV=development
   # API_PORT=5000
   # MAX_ITERATIONS=5
   ```

## Running the Server

```bash
python app.py
```

The API will be available at `http://localhost:5000`

## API Endpoints

### Health Check

```
GET /api/health
```

Returns server status.

### Run Agent

```
POST /api/run-agent
Content-Type: application/json

{
  "repo_url": "https://github.com/user/repo",
  "team_name": "Team Name",
  "leader_name": "Leader Name"
}
```

Runs the autonomous healing agent on the specified repository.

### Get Results

```
GET /api/results
```

Returns the last 10 healing session results.

## Response Format

```json
{
  "repository": "https://github.com/user/repo",
  "team_name": "Team Name",
  "leader_name": "Leader Name",
  "branch_name": "TEAM_NAME_LEADER_NAME_AI_Fix",
  "total_failures": 5,
  "total_fixes": 5,
  "final_status": "PASSED",
  "total_time": 145,
  "iterations": 3,
  "fixes": [
    {
      "file": "src/utils.py",
      "bug_type": "SYNTAX",
      "line": 15,
      "commit_message": "Fix syntax error",
      "status": "Fixed"
    }
  ],
  "timeline": [
    {
      "timestamp": "2026-02-19T10:30:00Z",
      "status": "FAILED",
      "iteration": 1
    }
  ],
  "final_score": 110
}
```

## Supported Bug Types

- **SYNTAX**: Syntax errors
- **LOGIC**: Logic errors and assertion failures
- **TYPE_ERROR**: Type mismatches
- **IMPORT**: Import and module errors
- **LINTING**: Code style issues
- **INDENTATION**: Indentation problems

## Architecture

The agent follows a multi-step healing process:

1. **Clone**: Clone the repository to a temporary directory
2. **Discover**: Find all test files
3. **Analyze**: Run tests and identify failures
4. **Iterate**: For up to 5 iterations:
   - Analyze failures
   - Apply fixes
   - Run tests again
   - Record progress
5. **Report**: Generate comprehensive results

## Limitations

- Currently supports Python and JavaScript tests
- Simple pattern-based fixes (can be enhanced with LLMs)
- Requires test framework presence
- No human intervention during execution

## Future Enhancements

- Integration with LangGraph for multi-agent orchestration
- Docker-based sandboxing for code execution
- Advanced LLM-based fix generation
- Support for more programming languages
- Real-time webhook notifications

## License

RIFT 2026 Hackathon
