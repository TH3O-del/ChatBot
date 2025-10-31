import os

def create_deployment_structure():
    print("🚀 Creating deployment structure...")
    
    folders = ['docs/company_docs', 'docs/catalogue', 'assets']
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        print(f"✅ Created folder: {folder}")
    
    requirements_content = """streamlit==1.28.0
Pillow==10.0.0
python-docx==1.1.0
"""
    with open('requirements.txt', 'w') as f:
        f.write(requirements_content)
    print("✅ Created requirements.txt")
    
    gitignore_content = """__pycache__/
*.pyc
.env
.DS_Store
*.log
*.tmp
"""
    with open('.gitignore', 'w') as f:
        f.write(gitignore_content)
    print("✅ Created .gitignore")
    
    readme_content = """# Microserve AI Assistant
AI chatbot for Microserve IT services.
"""
    with open('README.md', 'w') as f:
        f.write(readme_content)
    print("✅ Created README.md")
    
    print("🎉 All files created! Now move your documents and logo.")

if __name__ == "__main__":
    create_deployment_structure()