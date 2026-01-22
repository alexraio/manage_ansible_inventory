#!/usr/bin/env python3
import sys
import os
import argparse
import json
import re

class Host:
    def __init__(self, name, variables=None, line_index=None):
        self.name = name
        self.variables = variables if variables else {}
        self.line_index = line_index

    def to_string(self):
        # Reconstruct host line with variables
        parts = [self.name]
        for k, v in self.variables.items():
            parts.append(f"{k}={v}")
        return " ".join(parts)

class Group:
    def __init__(self, name, start_line=None):
        self.name = name
        self.hosts = []  # List of Host objects
        self.start_line = start_line # The line index of [group_name]
        self.end_line = None # The last line index belonging to this group (inclusive)

class Inventory:
    def __init__(self, path):
        self.path = path
        self.lines = []
        self.groups = {} # name -> Group object
        self.orphan_hosts = [] # Hosts defined before any group

    def load(self):
        if not os.path.exists(self.path):
            # If file doesn't exist, we start empty
            return

        with open(self.path, 'r') as f:
            self.lines = f.read().splitlines()

        current_group = None
        
        for idx, line in enumerate(self.lines):
            stripped = line.strip()
            
            # Skip comments and empty lines for semantic parsing, but keep in lines list
            if not stripped or stripped.startswith('#') or stripped.startswith(';'):
                continue

            # Check for group header
            group_match = re.match(r'^\[(.*)\]$', stripped)
            if group_match:
                group_name = group_match.group(1).strip()
                current_group = Group(group_name, start_line=idx)
                self.groups[group_name] = current_group
                continue

            # It's a host (or variable def, but assuming basic host lines for now)
            # Basic parsing: "hostname var1=val1 var2=val2"
            parts = stripped.split()
            hostname = parts[0]
            variables = {}
            for part in parts[1:]:
                if '=' in part:
                    k, v = part.split('=', 1)
                    variables[k] = v
            
            host = Host(hostname, variables, line_index=idx)
            
            if current_group:
                current_group.hosts.append(host)
                current_group.end_line = idx # Extend group end
            else:
                self.orphan_hosts.append(host)

    def save(self):
        with open(self.path, 'w') as f:
            f.write("\n".join(self.lines) + "\n")

    def add_group(self, group_name):
        if group_name in self.groups:
            print(f"Group '{group_name}' already exists.")
            return

        new_lines = []
        if self.lines and self.lines[-1].strip() != "":
             new_lines.append("") # Add spacing if needed
        
        new_lines.append(f"[{group_name}]")
        
        # Update lines and internal structure
        start_idx = len(self.lines) + (1 if new_lines[0] == "" else 0)
        self.lines.extend(new_lines)
        
        # In a real app we might want to reload/reparse, but for now just update dict
        # Actually easier to just append to lines and let the user re-load if they were doing multiple ops, 
        # but this script is one-shot.
        self.groups[group_name] = Group(group_name, start_line=start_idx)
        print(f"Group '{group_name}' added.")

    def add_host(self, hostname, group_name, variables_str=None):
        # 1. Check if group exists
        if group_name not in self.groups:
            # Create it if not exists? Or error? Requirement 10.2 says "Adds host under the correct group section"
            # It implies group should exist or we might need to create it. 
            # I'll enable auto-creation for better UX, or strictly follow "checks if group exists" pattern?
            # Let's try to add group if missing or fail? 
            # Requirement 10.1 is explicit about Add Group. 10.2 assumes "add host to group". 
            # I will fail if group doesn't exist to be safe, or auto-create. The persona "Alex" uses a script to "add new staging server to webservers group". 
            # Often scripts prefer auto-creation.
            # But let's error for now as per strict interpretation.
            print(f"Error: Group '{group_name}' not found. Create it first.")
            return

        group = self.groups[group_name]
        
        # 2. Check overlap
        for h in group.hosts:
            if h.name == hostname:
                print(f"Host '{hostname}' already exists in group '{group_name}'. Updating variables not implemented yet (or duplicates).")
                return

        # 3. Parse variables
        vars_dict = {}
        if variables_str:
            # naive splitting on comma or space?
            # User example: --vars "port=22"
            # Requirement 8.4 mentions spaces: 'ansible_ssh_common_args="-o Proxy..."'
            # Simpler approach: assume the user passes a string that can be appended directly, or key=val list
            # The prompt says "optional key-value string". 
            # To enable "port=22 foo=bar", we can just split by space if we don't support quotes.
            # For robustness, let's just accept the string and try to split carefully or just append.
            # But the Host class expects a dict.
            # Let's try simple space split for now for MVP.
            for pair in variables_str.split():
                 if '=' in pair:
                     k, v = pair.split('=', 1)
                     vars_dict[k] = v

        # 4. Insert into lines
        # We need to find the best place to insert.
        # Ideally at end_line of the group. 
        # But end_line might be None if group has no hosts.
        
        insert_idx = -1
        if group.hosts:
             # Insert after the last host
             last_host = group.hosts[-1]
             insert_idx = last_host.line_index + 1
        else:
             # Insert after group header
             insert_idx = group.start_line + 1
        
        # Construct line
        host = Host(hostname, vars_dict)
        line_content = host.to_string()
        
        self.lines.insert(insert_idx, line_content)
        
        # Update internal structure isn't strictly necessary for one-shot, but good for correctness if we added more logic
        print(f"Host '{hostname}' added to '{group_name}'.")


    def remove_host(self, hostname, group_name):
        if group_name not in self.groups:
            print(f"Group '{group_name}' not found.")
            return

        group = self.groups[group_name]
        target_host = None
        for h in group.hosts:
            if h.name == hostname:
                target_host = h
                break
        
        if not target_host:
            print(f"Host '{hostname}' not found in group '{group_name}'.")
            return
        
        # Remove line
        # We need to be careful with indices if we did multiple ops, but for one-shot it's fine.
        del self.lines[target_host.line_index]
        print(f"Host '{hostname}' removed from '{group_name}'.")

    def delete_group(self, group_name):
        if group_name not in self.groups:
            print(f"Group '{group_name}' not found.")
            return
            
        group = self.groups[group_name]
        
        # We need to delete from start_line to end_line... but wait
        # end_line in my parser was "last host line". 
        # What if there are comments or empty lines inside the group? 
        # My simple parser attached only hosts to groups.
        # "Script removes the group header and all host lines under that specific header."
        # The safest way is to remove lines that are semantically part of the group.
        # But if we want to "remove directory" style, we should probably remove everything until the next group header?
        # That seems risky for comments that might belong to the next group.
        # Let's stick to: Remove the header, and remove lines of known hosts in this group.
        # This leaves empty lines or comments, which is safer than deleting too much.
        
        # Collect indices to delete (header + host lines)
        indices_to_delete = [group.start_line]
        for h in group.hosts:
            indices_to_delete.append(h.line_index)
            
        # Delete in reverse order to preserve indices
        for idx in sorted(indices_to_delete, reverse=True):
            del self.lines[idx]
            
        print(f"Group '{group_name}' deleted.")

    # -- Query Methods --
    
    def list_groups(self):
        return list(self.groups.keys())

    def list_hosts(self, group_name=None):
        if group_name:
             if group_name not in self.groups:
                 print(f"Group '{group_name}' not found.")
                 return None
             return sorted([h.name for h in self.groups[group_name].hosts])

        # Return all unique hosts
        all_hosts = set()
        for g in self.groups.values():
            for h in g.hosts:
                all_hosts.add(h.name)
        for h in self.orphan_hosts:
             all_hosts.add(h.name)
        return sorted(list(all_hosts))

    def find_host(self, hostname):
        found_groups = []
        for g_name, group in self.groups.items():
            for h in group.hosts:
                # Match exact hostname or short hostname (before first dot)
                short_name = h.name.split('.')[0]
                if h.name == hostname or short_name == hostname:
                    found_groups.append(g_name)
        return found_groups

    def get_host_meta(self, hostname):
        # Return variables. What if host is in multiple groups with different vars?
        # Ansible merges them. We should probably merge them too.
        # For this script, let's just collect all vars found.
        merged_vars = {}
        found = False
        
        # Check orphans
        for h in self.orphan_hosts:
            if h.name == hostname:
                merged_vars.update(h.variables)
                found = True

        # Check groups
        for group in self.groups.values():
            for h in group.hosts:
                if h.name == hostname:
                    merged_vars.update(h.variables)
                    found = True
                    
        return merged_vars if found else None

def main():
    parser = argparse.ArgumentParser(description="Ansible Inventory Manager")
    parser.add_argument('--inventory', help="Path to inventory file", required=False)
    
    # Mutators
    parser.add_argument('--add-group', help="Add a new group")
    parser.add_argument('--add-host', help="Add a new host")
    parser.add_argument('--group', help="Target group for host operations")
    parser.add_argument('--vars', help="Variables for host (key=val string)")
    parser.add_argument('--remove-host', help="Remove a host from a group")
    parser.add_argument('--delete-group', help="Delete a group entirely")
    
    # Accessors
    parser.add_argument('--list-groups', action='store_true', help="List all groups")
    parser.add_argument('--list-hosts', action='store_true', help="List all hosts")
    parser.add_argument('--find-host', help="Find groups for a host")
    parser.add_argument('--host-meta', help="Get variables for a host")
    
    parser.add_argument('--json', action='store_true', help="Output in JSON format")

    args = parser.parse_args()

    # Determine inventory path
    inventory_path = args.inventory or os.environ.get('ANSIBLE_INVENTORY_PATH', 'hosts.ini')
    
    inv = Inventory(inventory_path)
    inv.load()

    # Operations
    changed = False

    if args.add_group:
        inv.add_group(args.add_group)
        changed = True
    
    if args.add_host:
        if not args.group:
            print("Error: --group is required for --add-host")
            sys.exit(1)
        inv.add_host(args.add_host, args.group, args.vars)
        changed = True

    if args.remove_host:
        if not args.group:
             print("Error: --group is required for --remove-host")
             sys.exit(1)
        inv.remove_host(args.remove_host, args.group)
        changed = True
        
    if args.delete_group:
        inv.delete_group(args.delete_group)
        changed = True

    if changed:
        inv.save()
    
    # Queries
    result = None
    if args.list_groups:
        result = inv.list_groups()
    elif args.list_hosts:
        result = inv.list_hosts(args.group)
        if result is None:
             sys.exit(1)
    elif args.find_host:
        result = inv.find_host(args.find_host)
    elif args.host_meta:
        result = inv.get_host_meta(args.host_meta)
        if result is None:
             print(f"Host '{args.host_meta}' not found.")
             sys.exit(1)

    # Output
    if result is not None:
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if isinstance(result, list):
                for item in result:
                    print(item)
            elif isinstance(result, dict):
                 for k, v in result.items():
                     print(f"{k}={v}")
            else:
                print(result)

if __name__ == "__main__":
    main()
