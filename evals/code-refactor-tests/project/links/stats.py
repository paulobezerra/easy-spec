def summary(clicks):
    total = 0
    for click in clicks:
        if click["bot"] == False:
            total = total + 1
    bots = 0
    for click in clicks:
        if click["bot"] == True:
            bots = bots + 1
    share = 0
    if len(clicks) > 0:
        share = bots * 100 // len(clicks)
    return {"human": total, "bot": bots, "bot_share": share}
