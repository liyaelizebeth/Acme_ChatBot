# Acme_ChatBot
ACME's authenticated role based AI assistant. This will allow users to query through customer details and issues and based on roles, update issues and next actions.

This system contains the below main components:
1. Streamlit UI
2. FastAPI for the application API
3. Keycloak for authentication and authorization (role based access)
4. OpenAI for LLM
5. FastMCP , for tool selection and execution
6. PostgreSQL for database
7. Redis for cached memory
8. Docker compose for local orchestration

Note : Except OpenAI, all other components run locally. For OpenAI we need valid API Key and stable internet connection.

## Architecture

![Architecture Diagram](Images/Architecture.png)

### Prerequisites
Install:

1. Docker desktop
2. python
3. Git
4. OpenAI API Key

# Setup instructions
1. Clone the repository

    '''
    git clone <repository-url>
    cd Acme_ChatBot
    '''

2. Create the .env file (The .env.example, doesnt contain the valid API key)

    '''
    cp .env.example .env
    '''

    Add your OpenAI API key in .env

    OPENAI_API_KEY=replace-with-your-key
    OPENAI_MODEL=gpt-4.1-mini

3. Validate docker-compose configuration

    '''
    docker compose config
    '''

4. Build and start the application.

    '''
    docker compose up -d --build
    ''''

5. Confirm all containers(services) are running/healthy

    '''
    docker compose ps
    '''

    Expected services:
        * postgres
        * redis
        * keycloak-db
        * keycloak
        * mcp-server
        * ui
        * api

6. To check service logs:

    '''
    docker compose logs -f <service_name>
    '''

7. Open the application

    * Streamlit UI - http://localhost:8501
    * FastAPI documentation - http://localhost:8000/docs
    * API health endpoint - http://localhost:8000/api/health
    * Keycloak - http://localhost:8080
    * MCP endpoint - http://localhost:9000/mcp
    * PostgreSQL host port - http://localhost:5433
    * Redis host port - http://localhost:6379

8. To stop application

    '''
    docker compose down
    '''

    To remove persisted data

    '''
    docker compose down -v
    ''''

# Request Flow

    User query ----> Streamlit --(bearer token)--> FastAPI -- (Validates JWT and Roles)--> LangGraph -- (Chooses Tool)--> MCP client ----> FastMCP server ----> PosgreSQL ----> Tool result ----> LLM generated result.

# How MCP is useful here?

    MCP provides a standard way for LLM to discover the external tools and choose the best out of them.

    Agent will ask MCP Server, which all tools are available, and based on the response from MCP Server the LLM, decides which tool to use. The MCP server will execute the query with this selected tool and return back the context to LLM.
     
    This helps to create a split of responsibility between LLM and MCP Server.

    Responsibilities of LLM:

        * Understanding user query
        * Deciding whether tool needed or not
        * Choosing the right tool
        * Convert result into user-friendly response.

    Responsibilities of MCP Server:

        * defining tool names and description
        * validating tool arguments
        * Executing the actual logic
        * Returning the response.

    Advantages:

        * Reusability of MCP server.
        * Independent Testing

# Evaluation of the model

Evaluation of the model has been ran against the cases mentioned in evaluation/cases.json through the run_evaluation.py. 
This will be testing the model against few queries to compare the expected tool selected and actual tool chosen and also the response.

The results are stored in evaluation/results.json
Also screenshot attached.

All 4 mentioned testcases passed here.

# AI assistance

Used AI as a coding assistant to learn new concepts like LangGraph, Model Context Protocol (MCP), FastMCP and Keycloak authentication. 

AI also suggested improvements to the architecture like separating business logic from the API layer, adding audit logging and separating MCP tool definitions from agent logic.

Took help in writing some initial code, troubleshoot problems, and improve the project documentation( README.md). 

I checked, tested, and updated everything before adding it to the final project.










