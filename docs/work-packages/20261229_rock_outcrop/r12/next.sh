#!/bin/bash
set -eu
for a in A B M D0; do
  bash "$J/finish.sh" "$a"
done
