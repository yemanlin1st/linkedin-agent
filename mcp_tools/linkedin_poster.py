def post_to_linkedin(text: str) -> str:
    # Deliberate staging interlock. No environment switch bypasses it.
    raise RuntimeError("Publication disabled pending OAuth and approval qualification")
