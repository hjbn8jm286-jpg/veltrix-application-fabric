# CAPABILITY-VERSION-SPEC

Required capability fields: capability_id, interface_version, input_type, output_type, permissions, timeout_ms, resource_limits, side_effects, error_states, compatible_range.

Connection rules:
1. Destination capability must be declared
2. Types must match or be in explicit alias table
3. `version_in_range(interface_version, compatible_range)` must hold
4. Module `interface_version` must satisfy composition required range (`>=1.0,<2.0` default)
5. Undeclared internal calls are impossible (handler key = module::capability)
