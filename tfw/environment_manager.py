import os
import subprocess
from pathlib import Path


def get_cloud_providers(repo_dir):
    """
    Get list of available cloud providers from terraform directory
    """
    terraform_dir = f"{repo_dir}/terraform"

    try:
        if not os.path.exists(terraform_dir):
            return []

        providers = []
        for item in os.listdir(terraform_dir):
            if os.path.isdir(os.path.join(terraform_dir, item)):
                providers.append(item)

        return sorted(providers)
    except Exception:
        return []


def find_cloud_providers_for_module_env(repo_dir, module_name, environment):
    """
    Find all cloud providers that contain the given module and environment
    Returns list of cloud provider names
    """
    if not module_name or not environment:
        return []

    cloud_providers = get_cloud_providers(repo_dir)
    matching_clouds = []

    for cloud in cloud_providers:
        # Check if module exists for this cloud provider
        modules = get_modules_for_cloud_provider(repo_dir, cloud)
        if module_name in modules:
            # Check if environment exists for this module in this cloud
            envs = get_envs_for_module(repo_dir, cloud, module_name)
            if environment in envs:
                matching_clouds.append(cloud)

    return matching_clouds


def find_cloud_provider_for_module_env(repo_dir, module_name, environment):
    """
    Find which cloud provider contains the given module and environment
    Returns the cloud provider name or empty string if not found
    """
    matching_clouds = find_cloud_providers_for_module_env(repo_dir, module_name, environment)
    return matching_clouds[0] if matching_clouds else ""


def get_cloud_provider(cloud_arg, repo_dir, module_name, environment):
    """
    Get cloud provider from argument or auto-detect based on module/environment
    """
    if cloud_arg:
        return cloud_arg

    # Auto-detect based on module and environment
    return find_cloud_provider_for_module_env(repo_dir, module_name, environment)


def get_modules_for_cloud_provider(repo_dir, cloud_provider):
    """
    Get list of modules available for a specific cloud provider
    """
    cloud_dir = f"{repo_dir}/terraform/{cloud_provider}"

    try:
        if not os.path.exists(cloud_dir):
            return []

        modules = []
        for item in os.listdir(cloud_dir):
            if os.path.isdir(os.path.join(cloud_dir, item)):
                modules.append(item)

        return sorted(modules)
    except Exception:
        return []


def get_envs_for_module(repo_dir, cloud_provider, module_name):
    """
    Get the list of environments that are defined for a module
    Looking for <env>.tfvars files in the envs directory
    Also checks for <env>.backend.tfvars files but doesn't require both to exist
    """
    envs_dir = f"{repo_dir}/terraform/{cloud_provider}/{module_name}/envs"

    try:
        if not os.path.exists(envs_dir):
            return []

        envs = set()
        for item in os.listdir(envs_dir):
            # Look for .tfvars files (primary indicator of environment)
            # Skip .backend.tfvars files as they are not the primary indicator
            if item.endswith('.tfvars') and not item.endswith('.backend.tfvars'):
                env_name = item.replace('.tfvars', '')
                envs.add(env_name)

        return sorted(list(envs))
    except Exception:
        return []


def get_single_environment_for_module(repo_dir, cloud_provider, module_name):
    """
    Get 'first' environment defined for a module
    """
    envs = get_envs_for_module(repo_dir, cloud_provider, module_name)
    return envs[0] if envs else ""
