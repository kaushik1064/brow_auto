import os

# Base directory
base_dir = "browser-automation-platform"

# Structure definition
structure = {
    "backend": {
        "files": ["main.py", "requirements.txt", "config.py"],
        "dirs": {
            "services": {
                "files": ["browser_service.py", "gemini_service.py", "whisper_service.py"]
            },
            "models": {
                "files": ["schemas.py"]
            }
        }
    },
    "frontend": {
        "files": ["package.json", "index.html"],
        "dirs": {
            "src": {
                "files": ["App.tsx"],
                "dirs": {
                    "components": {
                        "files": ["PromptInputBox.tsx", "ChatInterface.tsx"]
                    },
                    "services": {
                        "files": ["api.ts"]
                    }
                }
            }
        }
    },
    "README.md": None  # Single file at root
}

def create_structure(base_path, struct):
    """Recursively create folders and files from the structure definition."""
    for name, content in struct.items():
        if content is None:
            # Create single file
            file_path = os.path.join(base_path, name)
            open(file_path, 'w').close()
            print(f"Created file: {file_path}")
        elif isinstance(content, dict):
            # Create directory
            dir_path = os.path.join(base_path, name)
            os.makedirs(dir_path, exist_ok=True)
            print(f"Created directory: {dir_path}")
            # Create files in this directory
            for file in content.get("files", []):
                file_path = os.path.join(dir_path, file)
                open(file_path, 'w').close()
                print(f"Created file: {file_path}")
            # Create subdirectories
            if "dirs" in content:
                create_structure(dir_path, content["dirs"])

if __name__ == "__main__":
    os.makedirs(base_dir, exist_ok=True)
    create_structure(base_dir, structure)
    print("\n✅ Project structure created successfully!")
