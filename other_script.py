import subprocess
import sys

#IT
domain_py = "abstraction_domain.py"
in_domain_path = "flare-smallDomain.pddl"
out_domain_path = "flare-smallDomain-IT.pddl"
preds = "preds_IT.txt"

result = subprocess.run([sys.executable, domain_py, "--input_domain_path", in_domain_path, "--output_domain_path", out_domain_path, "--predicates_txt_path", preds], capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)

print("STDERR:")
print(result.stderr)

problem_py = "abstraction_problem.py"
in_problem_path = "flare-smallProblem.pddl"
out_problem_path = "flare-smallProblem-IT.pddl"
preds = "preds_IT.txt"

result = subprocess.run([sys.executable, problem_py, "--input_problem_path", in_problem_path, "--output_problem_path", out_problem_path, "--predicates_txt_path", preds], capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)

print("STDERR:")
print(result.stderr)

#OT
domain_py = "abstraction_domain.py"
in_domain_path = "flare-smallDomain.pddl"
out_domain_path = "flare-smallDomain-OT.pddl"
preds = "preds_OT.txt"

result = subprocess.run([sys.executable, domain_py, "--input_domain_path", in_domain_path, "--output_domain_path", out_domain_path, "--predicates_txt_path", preds], capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)

print("STDERR:")
print(result.stderr)

problem_py = "abstraction_problem.py"
in_problem_path = "flare-smallProblem.pddl"
out_problem_path = "flare-smallProblem-OT.pddl"
preds = "preds_OT.txt"

result = subprocess.run([sys.executable, problem_py, "--input_problem_path", in_problem_path, "--output_problem_path", out_problem_path, "--predicates_txt_path", preds], capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)

print("STDERR:")
print(result.stderr)

#not IT or OT
domain_py = "abstraction_domain.py"
in_domain_path = "flare-smallDomain.pddl"
out_domain_path = "flare-smallDomain-no_IT_OT.pddl"
preds = "preds_no_IT_OT.txt"

result = subprocess.run([sys.executable, domain_py, "--input_domain_path", in_domain_path, "--output_domain_path", out_domain_path, "--predicates_txt_path", preds], capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)

print("STDERR:")
print(result.stderr)

problem_py = "abstraction_problem.py"
in_problem_path = "flare-smallProblem.pddl"
out_problem_path = "flare-smallProblem-no_IT_OT.pddl"
preds = "preds_no_IT_OT.txt"

result = subprocess.run([sys.executable, problem_py, "--input_problem_path", in_problem_path, "--output_problem_path", out_problem_path, "--predicates_txt_path", preds], capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)

print("STDERR:")
print(result.stderr)
