import uuid

from wepppy.weppcloud.app import User, app, db

with app.app_context():
    assert db.engine.url.host == "127.0.0.1"
    db.create_all()
    for n in ("owner", "other"):
        email = n + "@example.invalid"
        if not User.query.filter_by(email=email).first():
            db.session.add(
                User(fs_uniquifier=uuid.uuid4().hex, email=email, active=True)
            )
    db.session.commit()
    print([(u.id, u.email) for u in User.query.all()])
