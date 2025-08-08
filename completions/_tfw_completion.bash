#!/bin/bash
# TFW Bash Completion Script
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

_tfw_find_cloud_providers_for_module_env() {
    local repo_dir="$1"
    local module_name="$2"
    local environment="$3"
    local matching_clouds=()
    
    while read -r cloud; do
        if [[ -n "$cloud" ]]; then
            local modules
            modules=$(_tfw_get_modules_for_cloud "$repo_dir" "$cloud")
            if echo "$modules" | grep -q "^${module_name}$"; then
                local envs
                envs=$(_tfw_get_envs_for_module "$repo_dir" "$cloud" "$module_name")
                if echo "$envs" | grep -q "^${environment}$"; then
                    matching_clouds+=("$cloud")
                fi
            fi
        fi
    done < <(_tfw_get_cloud_providers "$repo_dir")
    
    printf '%s\n' "${matching_clouds[@]}"
}

_tfw_completion() {
    local cur prev words cword
    _init_completion || return
    
    local repo_dir
    repo_dir=$(_tfw_get_repo_dir)
    
    # Terraform commands
    local terraform_commands=(
        plan apply destroy init fmt validate refresh import state
        taint untaint workspace output show graph version
    )
    
    # Parse existing arguments
    local cloud_arg=""
    local env_arg=""
    local terraform_cmd=""
    local module_name=""
    local i=1
    
    # Look for existing flags and arguments
    while [[ $i -lt ${#words[@]} ]]; do
        case "${words[$i]}" in
            -c|--cloud)
                if [[ $((i+1)) -lt ${#words[@]} ]]; then
                    cloud_arg="${words[$((i+1))]}"
                    i=$((i+2))
                else
                    i=$((i+1))
                fi
                ;;
            -e|--env)
                if [[ $((i+1)) -lt ${#words[@]} ]]; then
                    env_arg="${words[$((i+1))]}"
                    i=$((i+2))
                else
                    i=$((i+1))
                fi
                ;;
            -h|--help)
                i=$((i+1))
                ;;
            -*)
                i=$((i+1))
                ;;
            *)
                if [[ -z "$terraform_cmd" ]]; then
                    terraform_cmd="${words[$i]}"
                elif [[ -z "$module_name" ]]; then
                    module_name="${words[$i]}"
                fi
                i=$((i+1))
                ;;
        esac
    done
    
    # Handle completion based on current word position and previous word
    case "$prev" in
        -c|--cloud)
            # Complete cloud providers
            local cloud_providers
            cloud_providers=$(_tfw_get_cloud_providers "$repo_dir")
            COMPREPLY=($(compgen -W "$cloud_providers" -- "$cur"))
            return 0
            ;;
        -e|--env)
            # Complete environments
            local all_envs="all any"
            
            if [[ -n "$cloud_arg" && -n "$module_name" ]]; then
                # If we have both cloud and module, get specific environments
                local envs
                envs=$(_tfw_get_envs_for_module "$repo_dir" "$cloud_arg" "$module_name")
                all_envs="$all_envs $envs"
            elif [[ -n "$module_name" ]]; then
                # If we have module but no cloud, get environments from all matching clouds
                local cloud_providers
                cloud_providers=$(_tfw_get_cloud_providers "$repo_dir")
                while read -r cloud; do
                    if [[ -n "$cloud" ]]; then
                        local modules
                        modules=$(_tfw_get_modules_for_cloud "$repo_dir" "$cloud")
                        if echo "$modules" | grep -q "^${module_name}$"; then
                            local envs
                            envs=$(_tfw_get_envs_for_module "$repo_dir" "$cloud" "$module_name")
                            all_envs="$all_envs $envs"
                        fi
                    fi
                done < <(echo "$cloud_providers")
            else
                # No module specified yet, get all environments from all clouds/modules
                local cloud_providers
                cloud_providers=$(_tfw_get_cloud_providers "$repo_dir")
                while read -r cloud; do
                    if [[ -n "$cloud" ]]; then
                        local modules
                        modules=$(_tfw_get_modules_for_cloud "$repo_dir" "$cloud")
                        while read -r module; do
                            if [[ -n "$module" ]]; then
                                local envs
                                envs=$(_tfw_get_envs_for_module "$repo_dir" "$cloud" "$module")
                                all_envs="$all_envs $envs"
                            fi
                        done < <(echo "$modules")
                    fi
                done < <(echo "$cloud_providers")
            fi
            
            # Remove duplicates and provide completion
            all_envs=$(echo "$all_envs" | tr ' ' '\n' | sort -u | tr '\n' ' ')
            COMPREPLY=($(compgen -W "$all_envs" -- "$cur"))
            return 0
            ;;
    esac
    
    # Handle positional argument completion
    if [[ "$cur" == -* ]]; then
        # Complete flags
        local flags="-c --cloud -e --env -h --help"
        COMPREPLY=($(compgen -W "$flags" -- "$cur"))
        return 0
    fi
    
    # Determine what we're completing based on context
    if [[ -z "$terraform_cmd" ]]; then
        # Complete terraform command
        COMPREPLY=($(compgen -W "${terraform_commands[*]}" -- "$cur"))
    elif [[ -z "$module_name" ]]; then
        # Complete module name
        local all_modules=""
        
        if [[ -n "$cloud_arg" ]]; then
            # If cloud is specified, get modules for that cloud
            all_modules=$(_tfw_get_modules_for_cloud "$repo_dir" "$cloud_arg")
        else
            # Otherwise, get modules from all cloud providers
            local cloud_providers
            cloud_providers=$(_tfw_get_cloud_providers "$repo_dir")
            while read -r cloud; do
                if [[ -n "$cloud" ]]; then
                    local modules
                    modules=$(_tfw_get_modules_for_cloud "$repo_dir" "$cloud")
                    all_modules="$all_modules $modules"
                fi
            done < <(echo "$cloud_providers")
        fi
        
        # Remove duplicates
        all_modules=$(echo "$all_modules" | tr ' ' '\n' | sort -u | tr '\n' ' ')
        COMPREPLY=($(compgen -W "$all_modules" -- "$cur"))
    else
        # After module name, we might complete additional terraform arguments
        # For now, let's not complete anything specific
        COMPREPLY=()
    fi
    
    return 0
}

# Register the completion function
complete -F _tfw_completion tfw