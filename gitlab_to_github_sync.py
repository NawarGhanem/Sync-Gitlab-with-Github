import subprocess
import requests
import sys
import os

# ==============================
# ضع توكناتك هنا | Put your tokens here
# ==============================
GITLAB_TOKEN = "Git lab token"
GITHUB_TOKEN = "git hub toekn"
GITHUB_USERNAME = "username"
# ==============================

GITLAB_API = "https://gitlab.com/api/v4"
GITHUB_API = "https://api.github.com"

def get_gitlab_projects():
    print("📦 جاري جلب مشاريع GitLab... | Fetching GitLab projects...")
    projects = []
    page = 1
    while True:
        res = requests.get(
            f"{GITLAB_API}/projects",
            headers={"PRIVATE-TOKEN": GITLAB_TOKEN},
            params={"owned": True, "per_page": 100, "page": page}
        )
        data = res.json()
        if not data:
            break
        projects.extend(data)
        page += 1
    print(f"✅ تم العثور على | Found: {len(projects)} projects")
    return projects

def create_github_repo(name, description="", private=False):
    res = requests.post(
        f"{GITHUB_API}/user/repos",
        headers={
            "Authorization": f"token {GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json"
        },
        json={
            "name": name,
            "description": description,
            "private": private,
            "auto_init": False
        }
    )
    if res.status_code == 201:
        print(f"  ✅ تم إنشاء repo على GitHub | Created on GitHub: {name}")
    elif res.status_code == 422:
        print(f"  ℹ️ الـ repo موجود مسبقاً | Repo already exists: {name}")
    else:
        print(f"  ⚠️ خطأ | Error creating {name}: {res.json()}")

def push_to_github(gitlab_url, github_url, project_name):
    clone_path = f"_temp_{project_name}"
    try:
        # إضافة التوكن للـ URL | Add token to URL
        auth_gitlab = gitlab_url.replace("https://", f"https://oauth2:{GITLAB_TOKEN}@")
        auth_github = github_url.replace("https://", f"https://{GITHUB_USERNAME}:{GITHUB_TOKEN}@")

        print(f"  📥 جاري تحميل | Cloning: {project_name}")
        subprocess.run(["git", "clone", "--mirror", auth_gitlab, clone_path],
                      check=True, capture_output=True)

        print(f"  📤 جاري الرفع على GitHub | Pushing to GitHub: {project_name}")
        subprocess.run(["git", "-C", clone_path, "push", "--mirror", auth_github],
                      check=True, capture_output=True)

        print(f"  ✅ تم بنجاح | Done: {project_name}")
    except subprocess.CalledProcessError as e:
        print(f"  ❌ فشل | Failed: {project_name} - {e}")
    finally:
        # حذف المجلد المؤقت | Delete temp folder
        if os.path.exists(clone_path):
            subprocess.run(["rmdir", "/s", "/q", clone_path], shell=True)

def setup_gitlab_mirror(project_id, github_url):
    auth_github = github_url.replace("https://", f"https://{GITHUB_USERNAME}:{GITHUB_TOKEN}@")
    res = requests.post(
        f"{GITLAB_API}/projects/{project_id}/remote_mirrors",
        headers={"PRIVATE-TOKEN": GITLAB_TOKEN},
        json={
            "url": auth_github,
            "enabled": True,
            "keep_divergent_refs": True
        }
    )
    if res.status_code in [200, 201]:
        print(f"  🔄 تم تفعيل المزامنة التلقائية | Auto-sync enabled")
    else:
        print(f"  ⚠️ تعذر تفعيل المزامنة | Could not enable auto-sync: {res.json()}")

def main():
    print("=" * 50)
    print("🚀 بدء المزامنة | Starting sync...")
    print("=" * 50)

    projects = get_gitlab_projects()

    for project in projects:
        name = project["path"]
        description = project.get("description") or ""
        private = project["visibility"] != "public"
        gitlab_url = project["http_url_to_repo"]
        github_url = f"https://github.com/{GITHUB_USERNAME}/{name}.git"
        project_id = project["id"]

        print(f"\n📁 المشروع | Project: {name}")

        # 1. إنشاء repo على GitHub
        create_github_repo(name, description, private)

        # 2. رفع الكود والتاريخ
        push_to_github(gitlab_url, github_url, name)

        # 3. تفعيل المزامنة التلقائية
        setup_gitlab_mirror(project_id, github_url)

    print("\n" + "=" * 50)
    print("🎉 انتهى كل شي! | All done!")
    print("تحقق من GitHub لترى مشاريعك | Check GitHub to see your projects")
    print("=" * 50)

if __name__ == "__main__":
    main()
