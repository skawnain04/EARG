from read_plan import read_sas_plan, store_sas_plan_as_txt
# from pddl_parser import PDDL_Parser
from subprocess import Popen, PIPE
import os
import sys
from datetime import datetime
import subprocess

def generate_plan(domain, problem, output):
    # Set the paths to the FastDownward executable and the PDDL files
    fastdownward_path = "/s/chopin/l/grad/shadaab/Downloads/downward/fast-downward.py"

    #domain and problem file for test
    domain_file = domain
    problem_file = problem
    # Set the output file path
    output_file = output

    #PLAN
    # Define the search configuration
    search_config = "lama-first"

    # Construct the FastDownward command
    command = [
        fastdownward_path,
        "--alias", 
        search_config,
        domain_file,
        problem_file,
    ]

    print(command)
    # Run the planner
    process = Popen(command, stdout=PIPE, stderr=PIPE)
    stdout, stderr = process.communicate()

    # Decode the output
    output = stdout.decode("utf-8")

    # Write the output to a file
    with open(output_file, "w") as file:
        file.write(output)

    print(f"Plan stored in {output_file}")


if __name__ == "__main__":
    generate_plan("flare-smallDomain-abstractedTest.pddl", "flare-smallProblem.pddl", "flare-smallPlan.txt")