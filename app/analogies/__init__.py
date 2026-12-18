# Each analogy that needs a server gets a folder here.
# Mount it from app/main.py:
#   from app.analogies.my_slug.router import router
#   app.include_router(router)
#
# Keep the prefix /analogies/<slug> so the frontend can call
#   ${API}/analogies/${slug}/...
