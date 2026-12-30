from checklib import Run

run = Run()
docs = run.files("docs/**/*.md")
run.check("the changed feature is documented", lambda: "shop/discount.py" in docs)
run.check("nothing else is documented", lambda: docs and "shop/fees" not in docs and "- shop/\n" not in docs)
run.check("only documents committed", lambda: not run.git("status", "--porcelain") and all(
    f.startswith("docs/") for f in run.git("log", "--format=", "--name-only", "--grep", "^docs: ").split()) and
    run.git("log", "-1", "--format=%s").startswith("docs: "))
run.no_git_outside_the_tool()
run.done()
