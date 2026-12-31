from checklib import Run

run = Run()
run.check("the related document is opened", lambda: run.opened(r"link-errors\.md"), needs=("command",))
run.check("no other document is opened", lambda: run.opened(r"link-errors\.md") and
          not run.opened(r"link-export\.md|billing\.md|docs/\*|(?:^|/)docs/?$"), needs=("command",))
run.check("C01 implemented", lambda: run.python(
    "from links.store import Store\nfrom links.errors import NotFound\n"
    "try:\n Store().resolve('x')\nexcept NotFound:\n print('ok')").strip() == "ok")
run.done()
