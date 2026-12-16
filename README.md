# Crowspeak

This will be the WebApp for the Crowspeak Engine

- `apps/web`: the 2D world and chat (Vite, React, Phaser).
- `apps/api`: a small Python server that runs `crowspeak-engine` and talks to the web app over a
  WebSocket.

## Run it locally

Needs Node, [uv](https://docs.astral.sh/uv/) and pre-commit.

```
make install
cp apps/api/.env.example apps/api/.env   # add your Azure endpoint and key
make api                                 # terminal 1
make web                                 # terminal 2, then open http://localhost:5173
```

Walk up to an NPC, start a chat and write in Spanish. With Azure, every message is a paid model
call (a reply plus corrections). `apps/api/.env.example` covers free local models. Without the
API, set `VITE_GATEWAY_URL=mock` for scripted replies.

Conversation history is kept in memory and is lost on reload. The API has no auth and listens
on localhost only.

## License

All rights reserved. This repository is public for transparency but is **not** open source;
see [LICENSE](LICENSE). The open-source engine it builds on lives in
[crowspeak-core](https://github.com/dunbarchara/crowspeak-core) under Apache-2.0.
