#!/bin/bash

# Default inventory path, can be overridden by env var
INVENTORY_PATH="${ANSIBLE_INVENTORY_PATH:-hosts.ini}"

# Help function
show_help() {
    echo "Ansible Inventory Manager Wrapper"
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Commands:"
    echo "  --list-groups           List all groups"
    echo "  --list-hosts [group]    List all hosts (deduplicated), or hosts in specific group"
    echo "  --find-host <hostname>  Find which groups a host belongs to"
    echo "  --host-meta <hostname>  Show variables for a host"
    echo ""
    echo "Options:"
    echo "  --json                  Output in JSON format"
    echo "  --help                  Show this help message"
    echo ""
    echo "Note: Modifying inventory should be done via manage_inventory.py directly or extended here if needed."
    echo "Using inventory file: $INVENTORY_PATH"
}

# Check if inventory file exists (optional, let python handle it or warn)
# if [ ! -f "$INVENTORY_PATH" ]; then
#     echo "Warning: Inventory file '$INVENTORY_PATH' not found."
# fi

# Construct Python command
CMD=("python3" "manage_inventory.py" "--inventory" "$INVENTORY_PATH")

# Parse arguments
# The wrapper mirrors the python script for queries. 
# We could just pass $@ to python, but the requirement 4.2 says "Read-Only Interface: Primary interface for show and list commands".
# And "Formatting: Presents Python output in a clean, human-readable format".
# Since the Python script already does clean output, we can pass through.
# However, we need to handle the case where user runs pure arguments.

if [ $# -eq 0 ]; then
    show_help
    exit 0
fi

# We can simply forward all arguments to the python script
# The python script handles the flags.
"${CMD[@]}" "$@"
