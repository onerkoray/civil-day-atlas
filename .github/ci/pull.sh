#!/usr/bin/env bash
# Source from a Linux job. Leave the fully qualified reference in $image.
# Try official Docker images on ECR, Google's cache and finally Docker Hub.
pull_official() {
  local tag=$1 registry ref pass
  image=
  for pass in 1 2; do
    for registry in public.ecr.aws/docker/library mirror.gcr.io/library docker.io/library; do
      ref="$registry/$tag"
      echo "Pulling $ref (pass $pass)"
      if timeout -k 10s 150s docker pull "$ref"; then
        image=$ref
        return 0
      fi
    done
    if [[ $pass == 1 ]]; then sleep 15; fi
  done
  echo "::error::Unable to pull $tag from any registry" >&2
  return 1
}
