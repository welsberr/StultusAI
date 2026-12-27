"""Narrow adapter to GroundRecall's federation broker client.

The upstream client owns transport validation, authentication and verification.
This module does not publish, acknowledge or promote received material.
"""
import os
from pathlib import Path
import subprocess


def run(root, config, args):
    executable = config.get('broker_command', 'groundrecall-broker')
    url = config.get('broker_url')
    if not isinstance(executable, str) or not executable or not isinstance(url, str) or not url:
        raise ValueError('configure broker_command and broker_url in stultusai.local.json')
    command = [executable, args.broker_action, '--url', url]
    if args.broker_action != 'info':
        token = config.get('broker_token_file')
        if not isinstance(token, str) or not token:
            raise ValueError('configure broker_token_file in stultusai.local.json')
        command += ['--token-file', str(Path(token).expanduser().resolve())]
    if args.broker_action == 'catalog-discover':
        if not 1 <= args.limit <= 100:
            raise ValueError('limit must be between 1 and 100')
        command += ['--query', args.query, '--realm-id', args.realm, '--scope-id', args.scope, '--limit', str(args.limit)]
    elif args.broker_action == 'bundle-pull':
        # The adapter always requires the upstream verification inputs.
        private = Path(root).resolve() / 'private'
        if not private.is_dir() or private.is_symlink():
            raise ValueError('workspace private directory is missing or a symlink')
        os.chmod(private, 0o700)
        federation = private / 'federation'
        incoming = federation / 'incoming'
        for directory in (federation, incoming):
            if directory.is_symlink():
                raise ValueError('quarantine directory cannot be a symlink')
            directory.mkdir(mode=0o700, exist_ok=True)
            if not directory.is_dir() or not directory.resolve().is_relative_to(private):
                raise ValueError('invalid quarantine directory')
            os.chmod(directory, 0o700)
        command += ['--subscription-id', args.subscription, '--quarantine-dir', str(incoming),
                    '--local-subscription', str(Path(args.local_subscription).expanduser().resolve()),
                    '--verification-key-file', str(Path(args.verification_key_file).expanduser().resolve()),
                    '--key-id', args.key_id]
        if args.after_cursor:
            command += ['--after-cursor', args.after_cursor]
    try:
        return subprocess.run(command, check=False).returncode
    except OSError as e:
        raise ValueError(str(e)) from e
