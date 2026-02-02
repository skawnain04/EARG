import sys
import os

def read_sas_plan(file_path):
    """
    Read a SAS plan file and return a list of actions.

    Args:
        file_path (str): The path to the SAS plan file.

    Returns:
        list: A list of action names.
    """
    with open(file_path, 'r') as f:
        lines = f.readlines()

    actions = []
    for line in lines:
        line = line.strip()
        if line.startswith('('):
            action_name = line[1:line.index(' ')]
            actions.append(action_name)

    return actions

def store_sas_plan(file_path, file_dest):
    """
    Copy a SAS plan file to another location as plain text.

    Args:
        file_path (str): The path to the SAS plan file.
        file_dest (str): The path to write the plan text to.

    Returns:
        bool: True if successful, False if the source file does not exist.
    """
    if not os.path.exists(file_path):
        print(f"❌ Source SAS plan file '{file_path}' does not exist.")
        return False

    with open(file_path, 'r') as f:
        lines = f.readlines()

    with open(file_dest, "w") as out_f:
        out_f.writelines(lines)

    print(f"✅ Plan copied to '{file_dest}'.")
    return True

def store_sas_plan_as_txt(file_path, file_dest):
    """
    Read a SAS plan file and return a list of actions.

    Args:
        file_path (str): The path to the SAS plan file.

    Returns:
        list: A list of action names.
    """
    with open(file_path, 'r') as f:
        lines = f.readlines()

    #write file
    f = open(file_dest, "w")
    f.writelines(lines)
    f.close()

if __name__ == '__main__':
    plan_src = sys.argv[1]
    plan_dest = sys.argv[2]

    #store_sas_plan_as_txt("sas_plan", "copy_plan.txt")
    store_sas_plan_as_txt(plan_src, plan_dest)

