# shellcheck shell=bash
# Sourced by /etc/profile. Only an ordinary interactive SSH login as core
# may offer setup. Leave consoles, subshells, transfers and remote commands alone.
case $- in
    *i*)
        if [ -z "${_strix_login_seen:-}" ] && [ "$0" = -bash ] && [ -n "${SSH_CONNECTION:-}" ] && [ -n "${SSH_TTY:-}" ] &&
           [ -t 0 ] && [ -t 1 ] && [ -t 2 ] && [ "$(/usr/bin/id -un)" = core ]; then
            _strix_login_seen=1
            if [ -e /run/ostree-booted ] && [ ! -e /run/ostree-live ] &&
                 [ -x /usr/local/bin/host-setup ]; then
                /usr/local/bin/host-setup --auto ||
                    echo 'Setup is pending. Reconnect or run host-setup to continue.'
            fi
        fi
        ;;
esac
