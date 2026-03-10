import glob

files = glob.glob('**/pyproject.toml', recursive=True)
count = 0
for f in files:
    with open(f, 'r') as file:
        content = file.read()
    if 'requires-python = ">=3.12"' in content:
        content = content.replace('requires-python = ">=3.12"', 'requires-python = ">=3.11"')
        with open(f, 'w') as file:
            file.write(content)
        count += 1
        print(f"Updated {f}")
print(f"Successfully updated {count} files.")
