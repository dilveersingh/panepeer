# Three local workflows

Run these in a regular terminal using a fresh bus. Register each standalone mailbox with `panepeer register api` and `panepeer register web`. Substitute full IDs returned by earlier commands. Claude sessions should register via MCP instead.

## Hand off an API contract

```sh
panepeer --as api handoff web "Test pagination" "Cursor is optional" "api.py,client.ts" "Check both request formats"
panepeer --as web handoffs
panepeer --as web summary
panepeer --as web ack MESSAGE_ID
panepeer --as web search cursor
```

The search still returns the acknowledged message. Read the next page using the returned `before` cursor. File names in handoffs are inert text.

## Keep a release in order

```sh
panepeer --as api task-add "Publish schema"
panepeer --as web task-add "Update client" --priority high --depends SCHEMA_ID
panepeer --as api task-claim SCHEMA_ID
panepeer --as api task-done SCHEMA_ID
panepeer --as web task-claim CLIENT_ID
```

The second task stays blocked until the first is complete. Use `task-release CLIENT_ID` to give it back. After an unexpected exit wait five minutes, inspect the worktree and look for `abandoned` in `task-list`. Another registered session can run `task-recover CLIENT_ID`. Review changes before continuing.

## Check a contested edit

Use two registered Claude Code sessions in a disposable checkout. Have the first call relay_file_claim with the absolute path of a scratch file. Have the second request a Write to that path. Its PreToolUse hook should deny the request. Ask the first to call relay_file_release and retry the second edit with approval. Inspect `panepeer dashboard --once` between steps. Avoid shell-based writes during this test.
