import os
import subprocess
import re
import sys
from pathlib import Path

from .utils import red, yellow, magenta


def stream_command_output(cmd):
    """
    Stream command output live while capturing it for error checking
    Returns (return_code, combined_output)
    """
    process = subprocess.Popen(
        cmd,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1
    )
    
    output_lines = []
    
    try:
        while True:
            # Read line by line and print immediately
            output = process.stdout.readline()
            if output == '' and process.poll() is not None:
                break
            if output:
                print(output, end='')
                sys.stdout.flush()
                output_lines.append(output)
        
        return_code = process.poll()
        combined_output = ''.join(output_lines)
        return return_code, combined_output
        
    except KeyboardInterrupt:
        process.terminate()
        process.wait()
        raise
    finally:
        process.stdout.close()


def must_do_full_tf_init(environment):
    """
    Check if we need to do a full terraform init by comparing environment
    Returns True if the environment changed and we need to remove .terraform dir
    Returns False if no need to remove
    """
    tf_state_file = ".terraform/terraform.tfstate"

    if not os.path.exists(tf_state_file):
        return False

    try:
        with open(tf_state_file, 'r') as f:
            content = f.read()

        # Extract profile from state file
        profile_match = re.search(r'"profile"\s*:\s*"([^"]*)"', content)
        state_profile = profile_match.group(1) if profile_match else ""

        return environment != state_profile
    except Exception:
        return False


def tf_command_requires_vars(terraform_cmd):
    """
    Return True if the terraform command requires -var and -var-file arguments
    Return False if the command does not accept -var arguments
    """
    no_vars_commands = ["get", "output", "providers", "show", "state", "taint", "untaint", "version", "validate", "init"]
    return terraform_cmd not in no_vars_commands


def do_tf_prep(terraform_dir, backend_config, var_file, environment):
    """
    Prepare for running Terraform
    Change to module directory, validate input parameters, cleanup data in .terraform if needed
    """
    try:
        os.chdir(terraform_dir)
    except FileNotFoundError:
        red(f"ERROR: terraform dir '{terraform_dir}' does not exist (pwd: {os.getcwd()})")
        exit(1)

    if var_file and not os.path.exists(var_file):
        print(f"ERROR: Could not find var file '{var_file}'. Invalid environment/resource name or missing file for environment/resource")
        exit(1)

    if not os.path.exists(backend_config):
        print(f"ERROR: Could not find backend_config '{backend_config}'. Invalid environment/resource name or missing file for environment/resource")
        exit(1)

    # Remove .terraform dir only if the environment is different than the existing state
    if must_do_full_tf_init(environment):
        yellow("INFO: Existing state does not match current environment. Cleaning up state in .terraform")

        # Remove modules and terraform state but leave providers
        modules_dir = ".terraform/modules"
        state_file = ".terraform/terraform.tfstate"

        if os.path.exists(modules_dir):
            import shutil
            shutil.rmtree(modules_dir)

        if os.path.exists(state_file):
            os.remove(state_file)


def do_tf_init(backend_config):
    """
    Run terraform init
    The function 'do_tf_prep' MUST be run before this step
    """
    tf_init_args = f'-backend-config="{backend_config}"'

    # If we're running in automation, set -input=false
    if os.getenv('TF_IN_AUTOMATION'):
        tf_init_args += " -input=false"

    tf_init_cmd = f"terraform init {tf_init_args}"
    yellow(f"INFO: Running terraform init command: {tf_init_cmd}")

    try:
        # Run the command with live streaming
        return_code, combined_output = stream_command_output(tf_init_cmd)
        
        # Check for upgrade requirement
        if 'must use terraform init -upgrade' in combined_output.lower():
            red("ERROR: Terraform version constraints have changed. This means we must upgrade some provider versions to execute the module.")
            red("ERROR: This can have unexpected side effects, such as changing or deleting existing resources. Make sure you check the output carefully for any unanticipated changes.")
            red("ERROR: To resolve this issue, please update any necessary provider constraints in the applicable provider.tf files, remove the .terraform.lock.hcl file, and rerun the Terraform command.")
            exit(1)
        
        if return_code != 0:
            exit(return_code)

    except Exception as e:
        red(f"ERROR: Failed to run terraform init: {e}")
        exit(1)


def execute_tf(terraform_dir, backend_config, var_file, environment, terraform_cmd, tf_addl_args):
    """Execute terraform with the given parameters"""

    # Prepare for running terraform
    do_tf_prep(terraform_dir, backend_config, var_file, environment)

    var_file_arg = ""
    if tf_command_requires_vars(terraform_cmd) and var_file:
        var_file_arg = f" -var-file={var_file}"

    var_arg = ""
    if tf_command_requires_vars(terraform_cmd):
        var_arg = f" -var environment={environment}"

    # Run 'terraform init'
    do_tf_init(backend_config)

    # If the command is 'init', we're done
    if terraform_cmd == "init":
        return

    terraform_sh_cmd = f"terraform {terraform_cmd}{var_file_arg}{var_arg} {tf_addl_args}"

    yellow(f"INFO: Running terraform command: {terraform_sh_cmd}")

    try:
        return_code, _ = stream_command_output(terraform_sh_cmd)
        if return_code != 0:
            exit(return_code)
    except Exception as e:
        red(f"ERROR: Failed to run terraform command: {e}")
        exit(1)


def execute_module(repo_dir, cloud_provider, module_name, environment, terraform_cmd, tf_addl_args):
    """Execute a module for a single environment"""

    terraform_dir = f"{repo_dir}/terraform/{cloud_provider}/{module_name}"
    vars_file = f"envs/{environment}.tfvars"
    backend_config = f"envs/{environment}.backend.tfvars"

    yellow(f"INFO: Running terraform {terraform_cmd} '{module_name}' (cloud: {cloud_provider}) (environment: {environment}) in dir '{terraform_dir}'")
    execute_tf(terraform_dir, backend_config, vars_file, environment, terraform_cmd, tf_addl_args)
