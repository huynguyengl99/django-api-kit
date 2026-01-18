#!/usr/bin/env bash

if [ "$1" == "--fix" ]; then
  ruff check . --fix && black ./django_api_kit && toml-sort ./*.toml
else
  ruff check . && black ./django_api_kit --check && toml-sort ./*.toml --check
fi
