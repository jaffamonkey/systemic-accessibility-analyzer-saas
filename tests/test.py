from vibium import browser

# Launch a browser (you'll see it open!)
bro = browser.start()
vibe = bro.page()

# Go to a website
vibe.go("https://thebiguglywebsite.com/")
print("Loaded https://thebiguglywebsite.com/")

# Take a screenshot
png = vibe.screenshot()
with open("screenshot.png", "wb") as f:
    f.write(png)
print("Saved screenshot.png")

# Find and click the link
link = vibe.find("a")
print("Found link:", link.text())
link.click()
print("Clicked!")

# Close the browser
bro.stop()
print("Done!")