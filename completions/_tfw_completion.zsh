#compdef tfw

# TFW Zsh Completion Script
# This provides intelligent completion for TFW (Terraform wrapper FTW)

_tfw_get_repo_dir() {
    if git rev-parse --show-toplevel >/dev/null 2>&1; then
        git rev-parse --show-toplevel
    else
        pwd
    fi
}

_tfw_get_cloud_providers() {
    local repo_dir="$1"
    local terraform_dir="${repo_dir}/terraform"
    
    if [[ -d "$terraform_dir" ]]; then
        find "$terraform_dir" -maxdepth 1 -type d ! -path "$terraform_dir" -exec basename {} \; | sort
    fi
}

_tfw_get_modules_for_cloud() {
    local repo_dir="$1"
    local cloud_provider="$2"
    local cloud_dir="${repo_dir}/terraform/${cloud_provider}"
    
    if [[ -d "$cloud_dir" ]]; then
        find "$cloud_dir" -maxdepth 1 -type d ! -path "$cloud_dir" -exec basename {} \; | sort
    fi
}

_tfw_get_envs_for_module() {
    local repo_dir="$1"
    local cloud_provider="$2"
    local module_name="$3"
    local envs_dir="${repo_dir}/terraform/${cloud_provider}/${module_name}/envs"
    
    if [[ -d "$envs_dir" ]]; then
        find "$envs_dir" -name "*.tfvars" ! -name "*.backend.tfvars" -exec basename {} .tfvars \; | sort
    fi
}

_tfw_terraform_commands() {
    local commands=(
        'plan:Show execution plan'
        'apply:Apply changes'
        'destroy:Destroy resources'
        'init:Initialize working directory'
        'fmt:Format configuration files'
        'validate:Validate configuration'
        'refresh:Refresh state'
        'import:Import existing resources'
        'state:State management'
        'taint:Mark resource for recreation'
        'untaint:Remove taint from resource'
        'workspace:Workspace management'
        'output:Show output values'
        'show:Show current state or plan'
        'graph:Generate dependency graph'
        'version:Show version information'
    )
    _describe 'terraform commands' commands
}

_tfw_cloud_providers() {
    local repo_dir
    repo_dir=$(_tfw_get_repo_dir)
    local providers
    providers=$(_tfw_get_cloud_providers "$repo_dir")
    if [[ -n "$providers" ]]; then
        local -a provider_array
        provider_array=(${(f)providers})
        _describe 'cloud providers' provider_array
    fi
}

_tfw_modules() {
    local repo_dir
    repo_dir=$(_tfw_get_repo_dir)
    local cloud_arg=""
    local all_modules=""
    
    # Check if cloud provider is already specified
    for ((i=1; i <= $#words; i++)); do
        if [[ "$words[i]" == "-c" || "$words[i]" == "--cloud" ]]; then
            if [[ $((i+1)) -le $#words ]]; then
                cloud_arg="$words[$((i+1))]"
                break
            fi
        fi
    done
    
    if [[ -n "$cloud_arg" ]]; then
        # Get modules for specific cloud
        all_modules=$(_tfw_get_modules_for_cloud "$repo_dir" "$cloud_arg")
    else
        # Get modules from all clouds
        local cloud_providers
        cloud_providers=$(_tfw_get_cloud_providers "$repo_dir")
        while IFS= read -r cloud; do
            if [[ -n "$cloud" ]]; then
                local modules
                modules=$(_tfw_get_modules_for_cloud "$repo_dir" "$cloud")
                all_modules="$all_modules"$'\n'"$modules"
            fi
        done <<< "$cloud_providers"
    fi
    
    if [[ -n "$all_modules" ]]; then
        local -a module_array
        module_array=(${(f)$(echo "$all_modules" | sort -u | grep -v '^$')})
        _describe 'modules' module_array
    fi
}

_tfw_environments() {
    local repo_dir
    repo_dir=$(_tfw_get_repo_dir)
    local cloud_arg=""
    local module_arg=""
    local all_envs="all any"
    
    # Parse existing arguments
    for ((i=1; i <= $#words; i++)); do
        if [[ "$words[i]" == "-c" || "$words[i]" == "--cloud" ]]; then
            if [[ $((i+1)) -le $#words ]]; then
                cloud_arg="$words[$((i+1))]"
            fi
        elif [[ "$words[i]" == "-e" || "$words[i]" == "--env" ]]; then
            continue
        elif [[ "$words[i]" != "-"* && "$words[i]" != "tfw" ]]; then
            # This might be terraform command or module name
            # Skip terraform commands
            local terraform_commands=(plan apply destroy init fmt validate refresh import state taint untaint workspace output show graph version)
            local is_tf_cmd=0
            for cmd in "${terraform_commands[@]}"; do
                if [[ "$words[i]" == "$cmd" ]]; then
                    is_tf_cmd=1
                    break
                fi
            done
            if [[ $is_tf_cmd == 0 && -z "$module_arg" ]]; then
                module_arg="$words[i]"
            fi
        fi
    done
    
    if [[ -n "$cloud_arg" && -n "$module_arg" ]]; then
        # Get environments for specific cloud and module
        local envs
        envs=$(_tfw_get_envs_for_module "$repo_dir" "$cloud_arg" "$module_arg")
        all_envs="$all_envs"$'\n'"$envs"
    elif [[ -n "$module_arg" ]]; then
        # Get environments for module from all matching clouds
        local cloud_providers
        cloud_providers=$(_tfw_get_cloud_providers "$repo_dir")
        while IFS= read -r cloud; do
            if [[ -n "$cloud" ]]; then
                local modules
                modules=$(_tfw_get_modules_for_cloud "$repo_dir" "$cloud")
                if echo "$modules" | grep -q "^${module_arg}$"; then
                    local envs
                    envs=$(_tfw_get_envs_for_module "$repo_dir" "$cloud" "$module_arg")
                    all_envs="$all_envs"$'\n'"$envs"
                fi
            fi
        done <<< "$cloud_providers"
    else
        # Get all environments from all modules and clouds
        local cloud_providers
        cloud_providers=$(_tfw_get_cloud_providers "$repo_dir")
        while IFS= read -r cloud; do
            if [[ -n "$cloud" ]]; then
                local modules
                modules=$(_tfw_get_modules_for_cloud "$repo_dir" "$cloud")
                while IFS= read -r module; do
                    if [[ -n "$module" ]]; then
                        local envs
                        envs=$(_tfw_get_envs_for_module "$repo_dir" "$cloud" "$module")
                        all_envs="$all_envs"$'\n'"$envs"
                    fi
                done <<< "$modules"
            fi
        done <<< "$cloud_providers"
    fi
    
    local -a env_array
    env_array=(${(f)$(echo "$all_envs" | sort -u | grep -v '^$')})
    _describe 'environments' env_array
}

_tfw() {
    local context state state_descr line
    typeset -A opt_args
    
    _arguments -C \
        '(-c --cloud)'{-c,--cloud}'[Cloud provider]:cloud provider:_tfw_cloud_providers' \
        '(-e --env)'{-e,--env}'[Environment]:environment:_tfw_environments' \
        '(-h --help)'{-h,--help}'[Show help message]' \
        '1:terraform command:_tfw_terraform_commands' \
        '2:module name:_tfw_modules' \
        '*::additional args:_files'
    
    return 0
}

_tfw "$@"