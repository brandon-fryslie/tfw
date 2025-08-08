#!/usr/bin/env python3

import argparse
import os
import sys
import subprocess
import shutil
from pathlib import Path

# Static completion scripts are provided in _tfw_completion.bash and _tfw_completion.zsh

from .utils import red, yellow, magenta
from .environment_manager import (
    get_cloud_provider, get_cloud_providers, find_cloud_providers_for_module_env,
    get_envs_for_module, get_single_environment_for_module, get_modules_for_cloud_provider
)
from .terraform_executor import execute_module
from .interactive import select_environment_interactive, select_cloud_provider_interactive


def get_repo_dir():
    """Get repository directory"""
    try:
        result = subprocess.run(['git', 'rev-parse', '--show-toplevel'], 
                              capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return os.getcwd()


# Completion is handled by static completion scripts (_tfw_completion.bash and _tfw_completion.zsh)


def get_completion_scripts_dir():
    """Get the directory containing completion scripts"""
    return Path(__file__).parent.absolute()


def setup_bash_completion():
    """Setup bash completion using static completion script"""
    script_dir = get_completion_scripts_dir()
    bash_completion_script = script_dir / "_tfw_completion.bash"
    
    if not bash_completion_script.exists():
        red("✗ Bash completion script not found")
        return False
    
    bashrc_path = Path.home() / ".bashrc"
    completion_line = f'source "{bash_completion_script}"'
    
    # Check if already configured
    if bashrc_path.exists():
        with open(bashrc_path, 'r') as f:
            if str(bash_completion_script) in f.read() or completion_line in f.read():
                yellow("✓ Bash completion already configured")
                return True
    
    # Add completion line to .bashrc
    try:
        with open(bashrc_path, 'a') as f:
            f.write(f'\n# TFW static completion\n{completion_line}\n')
        yellow("✓ Bash completion added to ~/.bashrc")
        return True
    except Exception as e:
        red(f"✗ Failed to add bash completion: {e}")
        return False


def setup_zsh_completion():
    """Setup zsh completion using static completion script"""
    script_dir = get_completion_scripts_dir()
    zsh_completion_script = script_dir / "_tfw_completion.zsh"
    
    if not zsh_completion_script.exists():
        red("✗ Zsh completion script not found")
        return False
    
    # Try to install to system-wide zsh completion directory
    system_completion_dirs = [
        Path("/usr/local/share/zsh/site-functions"),
        Path("/usr/share/zsh/site-functions"),
        Path("/usr/share/zsh/vendor-completions")
    ]
    
    installed_system_wide = False
    for comp_dir in system_completion_dirs:
        if comp_dir.exists() and os.access(comp_dir, os.W_OK):
            try:
                target_file = comp_dir / "_tfw"
                shutil.copy2(zsh_completion_script, target_file)
                yellow(f"✓ Zsh completion installed to {target_file}")
                installed_system_wide = True
                break
            except Exception as e:
                red(f"Failed to install to {comp_dir}: {e}")
                continue
    
    if not installed_system_wide:
        # Fall back to sourcing from .zshrc
        zshrc_path = Path.home() / ".zshrc"
        completion_line = f'source "{zsh_completion_script}"'
        
        # Check if already configured
        if zshrc_path.exists():
            with open(zshrc_path, 'r') as f:
                if str(zsh_completion_script) in f.read() or completion_line in f.read():
                    yellow("✓ Zsh completion already configured")
                    return True
        
        # Add completion line to .zshrc
        try:
            with open(zshrc_path, 'a') as f:
                f.write(f'\n# TFW static completion\n{completion_line}\n')
            yellow("✓ Zsh completion added to ~/.zshrc")
            return True
        except Exception as e:
            red(f"✗ Failed to add zsh completion: {e}")
            return False
    
    return True


def get_current_shell():
    """Get the current shell"""
    shell = os.environ.get('SHELL', '').split('/')[-1]
    return shell


def setup_completions():
    """Setup completion subcommand"""
    print("TFW Static Completion Setup")
    print("============================")
    
    # Check if completion scripts exist
    script_dir = get_completion_scripts_dir()
    bash_script = script_dir / "_tfw_completion.bash"
    zsh_script = script_dir / "_tfw_completion.zsh"
    
    if not bash_script.exists():
        red("✗ Bash completion script not found")
        red(f"Expected: {bash_script}")
        return False
    
    if not zsh_script.exists():
        red("✗ Zsh completion script not found")
        red(f"Expected: {zsh_script}")
        return False
    
    yellow("✓ Static completion scripts found")
    
    current_shell = get_current_shell()
    print(f"Current shell: {current_shell}")
    
    # Setup completions based on shell or user choice
    success = False
    if current_shell == 'bash':
        success = setup_bash_completion()
    elif current_shell == 'zsh':
        success = setup_zsh_completion()
    else:
        print(f"Detected shell: {current_shell}")
        print("Choose which shell to configure:")
        print("1. Bash")
        print("2. Zsh")
        print("3. Both")
        
        try:
            choice = input("Enter choice (1/2/3): ").strip()
            
            if choice in ['1', '3']:
                success = setup_bash_completion() or success
            if choice in ['2', '3']:
                success = setup_zsh_completion() or success
        except (KeyboardInterrupt, EOFError):
            print("\nCancelled.")
            return False
    
    if success:
        print("\nSetup complete!")
        print("Please restart your shell or run 'source ~/.bashrc' (bash) or 'source ~/.zshrc' (zsh)")
        print("Then try: tfw <TAB> to test completions")
        print("")
        print("Note: TFW now uses static completion scripts instead of argcomplete.")
        print("No additional dependencies are required!")
        return True
    else:
        red("Setup failed!")
        return False


def get_system_timezone():
    """Get system timezone"""
    try:
        result = subprocess.run(['date', '+%Z'], capture_output=True, text=True)
        return result.stdout.strip()
    except:
        return 'UTC'


def usage():
    """Print usage information"""
    print("tfw: terraform wrapper ftw")
    print(f"usage: {sys.argv[0]} <terraform cmd> --env <environment> <module name> -- [tf addl args]")
    print(f"usage: {sys.argv[0]} <terraform cmd> --cloud <cloud_provider> --env <environment> <module name> -- [tf addl args]")
    print(f"usage: {sys.argv[0]} setup-completions")
    print("")
    print("cloud providers: aws, azure, gcp, etc (auto-detected if not specified)")
    print("module name: e.g., iam_roles, blog_deploy, etc")
    print("environment: e.g., dev, prod, staging, etc")
    print("")
    print("subcommands:")
    print("  setup-completions    Setup shell completion for tfw")


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(add_help=False, description="TFW: Terraform wrapper FTW")
    
    # Add arguments
    parser.add_argument('-c', '--cloud', dest='cloud_arg', default='', 
                       help='Cloud provider (aws, azure, gcp, etc)')
    parser.add_argument('-e', '--env', dest='environment_arg', default='',
                       help='Environment (dev, prod, staging, etc)')
    parser.add_argument('-h', '--help', action='store_true', help='Show this help message')
    
    parser.add_argument('terraform_cmd', nargs='?', default='',
                       help='Terraform command (plan, apply, destroy, etc)')
    parser.add_argument('module_name', nargs='?', default='',
                       help='Module name (iam_roles, blog_deploy, etc)')
    
    # Parse known args to handle the -- separator
    args, remaining = parser.parse_known_args()
    
    if args.help:
        usage()
        sys.exit(0)
    
    # Get terraform command and module from positional args if provided
    terraform_cmd = args.terraform_cmd
    module_arg = args.module_name
    
    # Handle additional args after --
    tf_addl_args = []
    separator_index = -1
    for i, arg in enumerate(remaining):
        if arg == '--':
            separator_index = i
            break
    
    if separator_index != -1:
        tf_addl_args = remaining[separator_index + 1:]
        remaining = remaining[:separator_index]
    
    # If terraform command or module not in positional args, try remaining args
    if not terraform_cmd and remaining:
        terraform_cmd = remaining[0]
        if len(remaining) > 1:
            module_arg = remaining[1]
    elif not module_arg and remaining:
        module_arg = remaining[0]
    
    return args.cloud_arg, args.environment_arg, module_arg, terraform_cmd, tf_addl_args


def main():
    """Main execution function"""
    try:
        # Check for setup-completions subcommand first
        if len(sys.argv) > 1 and sys.argv[1] == 'setup-completions':
            success = setup_completions()
            sys.exit(0 if success else 1)
        
        # Get repository directory
        repo_dir = get_repo_dir()
        
        # Parse arguments
        cloud_arg, environment_arg, module_arg, terraform_cmd, tf_addl_args = parse_args()
        
        # Set timezone
        os.environ['TZ'] = get_system_timezone()
        
        # Get module name (required)
        module_name = module_arg
        
        # Validate module name is provided
        if not module_name:
            red("ERROR: Must provide module name argument")
            usage()
            sys.exit(1)
        
        # Handle environment - interactive selection if not provided
        environment = environment_arg
        if not environment:
            available_clouds = get_cloud_providers(repo_dir)
            environment = select_environment_interactive(repo_dir, available_clouds, module_name)
            if not environment:
                red(f"ERROR: No environments found for module '{module_name}'")
                sys.exit(1)
        
        # Get cloud provider from argument, or auto-detect, or interactive selection
        if cloud_arg:
            cloud_provider = cloud_arg
        else:
            # Find all clouds that have this module/env combo
            matching_clouds = find_cloud_providers_for_module_env(repo_dir, module_name, environment)
            
            if len(matching_clouds) == 0:
                cloud_provider = ""
            elif len(matching_clouds) == 1:
                cloud_provider = matching_clouds[0]
            else:
                # Multiple clouds found - let user choose
                cloud_provider = select_cloud_provider_interactive(matching_clouds)
                if not cloud_provider:
                    sys.exit(1)
        
        # Validation
        if not terraform_cmd:
            red("ERROR: Must provide terraform command, e.g., plan, apply, import, etc")
            usage()
            sys.exit(1)
        
        if not cloud_provider:
            available_clouds = get_cloud_providers(repo_dir)
            if available_clouds:
                red(f"ERROR: Could not find cloud provider for module '{module_name}' and environment '{environment}'. Available clouds: {', '.join(available_clouds)}")
                red("Check that the module/environment combination exists")
            else:
                red("ERROR: No cloud providers found in terraform directory")
            usage()
            sys.exit(1)
        
        # Validate cloud provider exists
        available_clouds = get_cloud_providers(repo_dir)
        if cloud_provider not in available_clouds:
            red(f"ERROR: Cloud provider '{cloud_provider}' not found. Available: {', '.join(available_clouds)}")
            sys.exit(1)
        
        yellow(f"INFO: Executing Terraform command '{terraform_cmd}' (cloud: {cloud_provider}) (environment: {environment}) (module: {module_name}) (addl_args: {' '.join(tf_addl_args)})")
        
        # Determine environments to run
        envs = []
        if environment == "all":
            envs = get_envs_for_module(repo_dir, cloud_provider, module_name)
        elif environment == "any":
            envs = [get_single_environment_for_module(repo_dir, cloud_provider, module_name)]
        else:
            all_envs = get_envs_for_module(repo_dir, cloud_provider, module_name)
            for e in all_envs:
                import re
                if re.match(f"^{environment}$", e):
                    envs.append(e)
        
        # Check to ensure some envs were passed in
        if not envs:
            red(f"ERROR: No envs matched pattern: {environment}. Available envs: {' '.join(get_envs_for_module(repo_dir, cloud_provider, module_name))}")
            sys.exit(1)
        
        yellow(f"INFO: Running module {magenta(module_name)} on {magenta(cloud_provider)} for envs: {magenta(' '.join(envs))}")
        
        # Execute for each environment
        for env in envs:
            execute_module(repo_dir, cloud_provider, module_name, env, terraform_cmd, ' '.join(tf_addl_args))
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        red(f"ERROR: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()