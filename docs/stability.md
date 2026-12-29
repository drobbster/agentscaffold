# Stability

AgentScaffold 1.0.0 is a Production/Stable release.

From 1.0.0 the project follows [Semantic Versioning](https://semver.org/).
A breaking change to a covered surface requires a new major version.

## Covered surfaces

The stability commitment covers:

- Documented `scaffold` CLI commands and their documented flags, as listed
  in the [CLI Reference](cli-reference.md)
- Documented MCP tools, including the tools listed in
  [Platform Integration](platform-integration.md), the
  [User Guide](user-guide.md), and the README
- Documented `scaffold.yaml` configuration keys in the
  [Configuration Reference](configuration.md)

Compatible 1.x releases keep those documented names, flags, arguments, and
configuration keys working. Additive documented commands, tools, flags, or
keys may appear in a minor release.

## Not covered

The commitment does not cover:

- Experimental features, including the opt-in `scaffold benchmark` commands
  and the `[benchmark]` extra
- Internal Python APIs: importing modules under `agentscaffold` other than
  reading the installed package version
- Files a project is expected to regenerate after upgrade, such as agent
  routing blocks and editor hooks
- A graph rebuild when the release notes say one is required

Release notes still call out upgrade actions. Restart the MCP server after
upgrading.

## Versioning before 1.0

Releases before 1.0.0 used a pre-1.0 policy: a minor version could introduce
additive features and small behavior changes. That policy ends at 1.0.0.
