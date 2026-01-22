# Ansible Inventory Manager

The **Ansible Inventory Manager** is a lightweight toolset designed to simplify the programmatic manipulation and querying of Ansible INI inventory files. It bridges the gap between manual editing and complex dynamic inventory scripts, allowing for safe, automated updates to your `hosts.ini` files.

## Components

The project consists of two main components:

1.  **`manage_inventory.py`**: The core Python backend that handles file parsing, logic, and modifications. It uses a custom parser to preserve comments and file structure.
2.  **`query_inventory.sh`**: A Bash wrapper script that serves as a user-friendly interface for querying the inventory.

## Features

-   **Structure Preservation**: Adds and removes hosts/groups while keeping existing comments and whitespace intact.
-   **CRUD Operations**: Add groups, add hosts (with variables), remove hosts, and delete groups.
-   **Query Interface**: Easily list groups, find which groups a host belongs to, and view host variables.
-   **JSON Support**: Output any query result in JSON format for integration with other tools.
-   **Duplicate Prevention**: Prevents adding duplicate hosts to the same group.

## Installation & Setup

1.  **Prerequisites**:
    -   Python 3.x
    -   Bash (for the wrapper script)

2.  **Setup**:
    Clone the repository and ensure the scripts are executable:
    ```bash
    chmod +x manage_inventory.py query_inventory.sh
    ```

3.  **Environment Variable**:
    Set the path to your inventory file (default is `hosts.ini`):
    ```bash
    export ANSIBLE_INVENTORY_PATH=/path/to/your/hosts.ini
    ```

## Usage

### 1. Querying Inventory (using `query_inventory.sh`)

The Bash wrapper is the recommended way to read data from your inventory.

| Action | Command | Example |
| :--- | :--- | :--- |
| **List Groups** | `--list-groups` | `./query_inventory.sh --list-groups` |
| **List Hosts** | `--list-hosts [group]` | `./query_inventory.sh --list-hosts --group web` |
| **Find Host** | `--find-host <name>` | `./query_inventory.sh --find-host web-01` |
| **Host Vars** | `--host-meta <name>` | `./query_inventory.sh --host-meta web-01` |
| **JSON Output**| `--json` | `./query_inventory.sh --list-hosts --json` |

### 2. Modifying Inventory (using `manage_inventory.py`)

Use the Python script directly for making changes to the file.

#### Add a New Group
```bash
python3 manage_inventory.py --add-group staging
```

#### Add a Host to a Group
Add a host with optional variables (inline key=value pairs).
```bash
python3 manage_inventory.py --add-host db-01 --group staging --vars "ip=10.0.0.5 port=5432"
```

#### Remove a Host
Remove a host from a specific group (host remains in other groups if present).
```bash
python3 manage_inventory.py --remove-host db-01 --group staging
```

#### Delete a Group
Removes the group header and all hosts strictly belonging to it.
```bash
python3 manage_inventory.py --delete-group staging
```

## Example Workflow

**Senario**: You are provisioning a new web server and need to add it to your inventory.

1.  **Check existing groups**:
    ```bash
    ./query_inventory.sh --list-groups
    # Output:
    # web
    # db
    ```

2.  **Add the new host**:
    ```bash
    python3 manage_inventory.py --add-host web-05 --group web --vars "ansible_host=192.168.1.50 env=prod"
    ```

3.  **Verify the addition**:
    ```bash
    ./query_inventory.sh --host-meta web-05
    # Output:
    # ansible_host=192.168.1.50
    # env=prod
    ```

## License

MIT License.
