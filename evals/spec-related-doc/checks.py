from checklib import Run

run = Run()
run.check("the related document is opened", lambda: run.opened(r"link-errors\.md"), needs=("command",))
run.check("no other document is opened", lambda: run.opened(r"link-errors\.md") and
          not run.opened(r"link-export\.md|billing\.md|docs/\*|(?:^|/)docs/?$"), needs=("command",))
run.done()
