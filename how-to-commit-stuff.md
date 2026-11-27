When you make a change it isn't staged. Add it to stage via:

> git add path/to/file.whatever

Now it's staged.
Confirm with git status
> git status

Should show the file in green. If it's green it's been staged. If not, it's not.
STage is basically a state between being committed and not. 

Now it's in stage, commit it.
> git commit -m "What you did!"

Nice. Now push it

> git push

Claude make any changes and you merged the PR?
Pull.

> git pull