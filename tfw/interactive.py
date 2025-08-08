import sys
from .utils import yellow, green, red


def interactive_select(prompt, options, allow_multiple=False):
    """
    Interactive selection from a list of options
    Returns selected option(s) or None if cancelled
    """
    if not options:
        return None
    
    if len(options) == 1:
        return options[0] if not allow_multiple else [options[0]]
    
    print(f"\n{prompt}")
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")
    
    if allow_multiple:
        print(f"  a. all")
    print(f"  q. quit")
    
    while True:
        try:
            choice = input(f"\nSelect (1-{len(options)}" + (", a" if allow_multiple else "") + ", q): ").strip().lower()
            
            if choice == 'q':
                print("Cancelled.")
                sys.exit(0)
            
            if allow_multiple and choice == 'a':
                return options
            
            if choice.isdigit():
                index = int(choice) - 1
                if 0 <= index < len(options):
                    return options[index] if not allow_multiple else [options[index]]
            
            red("Invalid selection. Please try again.")
            
        except KeyboardInterrupt:
            print("\nCancelled.")
            sys.exit(0)
        except EOFError:
            print("\nCancelled.")
            sys.exit(0)


def get_all_environments_for_module(repo_dir, cloud_providers, module_name):
    """
    Get all unique environments across all cloud providers for a module
    """
    from .environment_manager import get_envs_for_module, get_modules_for_cloud_provider
    
    all_envs = set()
    
    for cloud in cloud_providers:
        modules = get_modules_for_cloud_provider(repo_dir, cloud)
        if module_name in modules:
            envs = get_envs_for_module(repo_dir, cloud, module_name)
            all_envs.update(envs)
    
    return sorted(list(all_envs))


def select_environment_interactive(repo_dir, cloud_providers, module_name):
    """
    Interactively select an environment for the given module
    """
    available_envs = get_all_environments_for_module(repo_dir, cloud_providers, module_name)
    
    if not available_envs:
        return None
    
    selected_env = interactive_select(
        f"Available environments for module '{module_name}':",
        available_envs
    )
    
    return selected_env


def select_cloud_provider_interactive(cloud_providers):
    """
    Interactively select a cloud provider from multiple options
    """
    selected_cloud = interactive_select(
        "Multiple cloud providers found for this module/environment combination:",
        cloud_providers
    )
    
    return selected_cloud