# Using fjell-store-codec 0.1.0 with an agent

A storage address and the key inside the content can disagree. Validate them together when crossing a storage boundary.

**Read first.** Open [FJELL_AGENT.json](FJELL_AGENT.json) beside this file. Check `distribution` against the application before selecting `StoreCodec`, `Packet`, `label`. Use a checked source revision and its lockfile. A version label alone does not establish registry availability.

Use pack and unpack on a complete validated Item. Change only the expected owner and require an error. A successful JSON parse cannot substitute for this address check.

**Skip it when appropriate.** A local object that never becomes a storage address needs no packet encoding.

**First test.** Exchange the bodies while keeping both addresses fixed. Fail the read before returning either body to the application.

Choose the [API references](agent/api.md), [integration guide](agent/use.md), [verification steps](agent/verify.md) or [task instructions](agent/SKILL.md). Use the source instructions only in a matching checkout. This guidance grants no access or permission to change a service.

---

## Working in the source repository

The following project notes apply to the source checkout. Some commands and links refer to tests or tools omitted from installed packages. Check the cited revision before comparing results.

# Working on python-store-codec

Can another runtime read precisely the record I wrote? Two teams can use registration zero in the same season. Store Codec keeps the ID type, both parents and the authorized scope in the address, and checks that the body still belongs there.

## Decide before coding

Choose this codec when two storage engines or runtimes must agree on a physical address or compare a complete value byte for byte. Use `pack` for one Item. Use `snapshot` before a whole import to catch duplicate identities, missing parents and dangling references.

For an ordinary local table, a primary key and a database constraint may suffice. For projections, use Fjell Schema. For arbitrary JSON, hydrated graphs, fractional numbers or transparent migration of legacy layouts, choose a different format.

1. Identify the authorized scope, kind, ID type, complete nearest-parent-first path and required operations. A role or label from a URL is insufficient to authorize a read.
2. Read [the runnable example](examples/demo.py) and [playbooks](docs/playbooks.md). Reproduce the smallest relevant case with synthetic data.
3. Add the missing test first. Keep versioned fixtures and existing consumers working. A change to stored bytes needs a new format, a compatibility reader and a reviewed migration.
4. Test the public interface and an error path. Do not turn a missing feature into a quiet fallback. Leave real user records, production environments and release tags alone.
5. Report the revision, runtime, commands, failures, evidence and limits. Keep credentials, full records and physical keys out of logs.

## Verify here

Use Python 3.11+ in a virtual environment. The included account and season fixtures run locally. No service or database is required.

```sh
python -m pip install -e '.[dev]'
python -m pip check && ruff check src tests && ruff format --check src tests
mypy src && python -m pytest && python examples/demo.py && python -m build
```

The example returns five rows and reads −1250 minor units from entry zero in statement 2026-11, account acct-7.

A validated envelope proves shape and address consistency. It cannot prove origin, freshness, authorization or durable storage.
