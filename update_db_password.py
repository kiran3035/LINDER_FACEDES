import sys
sys.path.insert(0, 'd:\\LINDER_FACEDES\\packages\\storage')
sys.path.insert(0, 'd:\\LINDER_FACEDES\\packages\\auth')
from lindner_storage import FirestoreAdapter
from lindner_auth import hash_password

db = FirestoreAdapter()
hashed = hash_password("admin123!")
db.update('users', 'ef9e9e35-766d-4640-9ca3-80d2434faecd', {'password_hash': hashed})
print("Successfully generated and updated password hash:", hashed)
