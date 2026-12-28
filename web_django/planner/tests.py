from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Booking, Cinema, CinemaSession, Genre, Hall, Movie, Tag, Ticket


class ApiFlowTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            "admin", "admin@example.com", "pass12345"
        )
        self.user = User.objects.create_user("user", "user@example.com", "pass12345")
        self.genre = Genre.objects.create(name="Драма", owner=self.admin)
        self.movie = Movie.objects.create(
            title="Тестовый фильм",
            genre=self.genre,
            author=self.admin,
            status_id="now",
            duration=90,
            premiere_date=timezone.now(),
        )
        self.cinema = Cinema.objects.create(name="Театр", address="ул. Тестовая")
        self.hall = Hall.objects.create(
            cinema=self.cinema, name="Зал 1", rows_count=5, seats_per_row=10
        )
        self.session = CinemaSession.objects.create(
            movie=self.movie,
            hall=self.hall,
            starts_at=timezone.now() + timedelta(days=1),
            price=300,
        )

    def test_register_returns_jwt(self):
        response = self.client.post(
            "/api/register/",
            {"username": "newcomer", "email": "new@example.com", "password": "pass12345"},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertTrue(User.objects.filter(username="newcomer").exists())

    def test_read_is_public_but_writes_are_scoped(self):
        self.assertEqual(self.client.get("/api/movies/").status_code, 200)
        self.assertEqual(self.client.get("/api/cinemas/").status_code, 200)
        self.assertIn(self.client.post("/api/movies/", {"title": "x"}).status_code, (401, 403))

        self.client.force_authenticate(self.user)
        self.assertEqual(
            self.client.post("/api/cinemas/", {"name": "x", "address": "y"}).status_code, 403
        )

        self.client.force_authenticate(self.admin)
        self.assertEqual(
            self.client.post("/api/cinemas/", {"name": "x", "address": "y"}).status_code, 201
        )

    def test_booking_and_ticket_flow(self):
        self.client.force_authenticate(self.user)
        booking_response = self.client.post(
            "/api/bookings/", {"session": self.session.pk}, format="json"
        )
        self.assertEqual(booking_response.status_code, 201, booking_response.data)
        booking_id = booking_response.data["id"]
        self.assertEqual(Booking.objects.get(pk=booking_id).user, self.user)

        ticket_data = {
            "booking": booking_id,
            "session": self.session.pk,
            "row": 1,
            "seat_number": 1,
            "price": "300.00",
        }
        response = self.client.post("/api/tickets/", ticket_data, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Ticket.objects.count(), 1)

        duplicate = self.client.post("/api/tickets/", ticket_data, format="json")
        self.assertEqual(duplicate.status_code, 400, duplicate.data)

        other = User.objects.create_user("other", password="pass12345")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get("/api/bookings/").json(), [])

    def test_admin_only_stats_and_users(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get("/api/users/").status_code, 403)
        self.assertEqual(self.client.get("/api/stats/").status_code, 403)

        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/users/").status_code, 200)
        stats = self.client.get("/api/stats/")
        self.assertEqual(stats.status_code, 200)
        self.assertEqual(stats.data["movies"], 1)

    def test_ticket_price_is_assigned_by_server(self):
        self.client.force_authenticate(self.user)
        booking = self.client.post(
            "/api/bookings/", {"session": self.session.pk}, format="json"
        )
        self.assertEqual(booking.status_code, 201, booking.data)

        response = self.client.post(
            "/api/tickets/",
            {
                "booking": booking.data["id"],
                "session": self.session.pk,
                "row": 3,
                "seat_number": 4,
                "price": "1.00",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Decimal(response.data["price"]), Decimal("300.00"))
        self.assertEqual(Ticket.objects.get(pk=response.data["id"]).price, Decimal("300.00"))

    def test_access_token_can_be_refreshed(self):
        token = self.client.post(
            "/api/token/", {"username": "user", "password": "pass12345"}, format="json"
        )
        self.assertEqual(token.status_code, 200, token.data)
        self.assertIn("refresh", token.data)

        refreshed = self.client.post(
            "/api/token/refresh/", {"refresh": token.data["refresh"]}, format="json"
        )
        self.assertEqual(refreshed.status_code, 200, refreshed.data)
        self.assertIn("access", refreshed.data)

        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + refreshed.data["access"])
        created = self.client.post(
            "/api/movies/", {"title": "После обновления токена", "status": "soon", "duration": 80},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.data)

    def test_session_validation(self):
        self.client.force_authenticate(self.admin)
        self.movie.status_id = "archive"
        self.movie.save()
        response = self.client.post(
            "/api/sessions/",
            {
                "movie": self.movie.pk,
                "hall": self.hall.pk,
                "starts_at": timezone.now() + timedelta(days=2),
                "price": "300.00",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)


class WebViewTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("webuser", password="pass12345")
        self.genre = Genre.objects.create(name="Комедия", owner=self.user)
        self.tag = Tag.objects.create(name="новинка")
        self.movie = Movie.objects.create(
            title="Весёлый фильм",
            genre=self.genre,
            author=self.user,
            status_id="now",
            duration=100,
            premiere_date=timezone.now(),
        )
        self.movie.tags.add(self.tag)
        self.archived = Movie.objects.create(
            title="Старый фильм", author=self.user, status_id="archive"
        )
        self.cinema = Cinema.objects.create(name="Кинотеатр", address="ул. Центральная")
        self.hall = Hall.objects.create(
            cinema=self.cinema, name="Зал 1", rows_count=4, seats_per_row=8
        )
        self.session = CinemaSession.objects.create(
            movie=self.movie,
            hall=self.hall,
            starts_at=timezone.now() + timedelta(days=1),
            price=250,
        )

    def test_catalog_filters_and_detail(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Весёлый фильм")

        response = self.client.get("/", {"status": "archive"})
        self.assertContains(response, "Старый фильм")
        self.assertNotContains(response, "Весёлый фильм")

        response = self.client.get("/", {"q": "Весёлый"})
        self.assertContains(response, "Весёлый фильм")
        self.assertNotContains(response, "Старый фильм")

        detail = self.client.get(f"/movies/{self.movie.pk}/")
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, self.cinema.name)
        self.assertContains(detail, "Сеансы")

    def test_schedule(self):
        response = self.client.get("/sessions/")
        self.assertContains(response, "Весёлый фильм")

        response = self.client.get("/sessions/", {"cinema": self.cinema.pk})
        self.assertContains(response, self.hall.name)

        response = self.client.get("/sessions/", {"date": "not-a-date"})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.hall.name)
        self.assertContains(response, "На выбранный период сеансов нет")

    def test_add_movie_requires_login(self):
        response = self.client.post("/", {"title": "Новый"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

        self.client.force_login(self.user)
        response = self.client.post(
            "/",
            {
                "title": "Добавленный фильм",
                "description": "Описание",
                "status": "soon",
                "duration": 90,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Movie.objects.filter(title="Добавленный фильм").exists())

    def test_required_form_fields_show_django_error(self):
        self.client.force_login(self.user)
        response = self.client.post("/", {})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.", count=2)
        self.assertFalse(Movie.objects.filter(title="").exists())


class IntegrationScenarioTests(APITestCase):
    """End-to-end API scenarios IT-01..IT-05 and web scenario TC-W01."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            "admin", "admin@example.com", "pass12345"
        )
        self.user = User.objects.create_user("viewer", password="pass12345")
        self.genre = Genre.objects.create(name="Драма", owner=self.admin)
        self.tag = Tag.objects.create(name="премьера")
        self.movie = Movie.objects.create(
            title="Главный фильм",
            author=self.admin,
            status_id="now",
            duration=110,
            premiere_date=timezone.now(),
            genre=self.genre,
        )
        self.movie.tags.add(self.tag)
        self.other_movie = Movie.objects.create(
            title="Другой фильм", author=self.admin, status_id="archive", duration=80
        )
        self.cinema = Cinema.objects.create(name="Киноцентр", address="ул. Главная")
        self.hall = Hall.objects.create(
            cinema=self.cinema, name="Зал A", rows_count=4, seats_per_row=8
        )
        self.starts_at = timezone.now() + timedelta(days=1)
        self.session = CinemaSession.objects.create(
            movie=self.movie,
            hall=self.hall,
            starts_at=self.starts_at,
            price=350,
        )

    def test_it_01_register_login_and_protected_write(self):
        registered = self.client.post(
            "/api/register/",
            {"username": "newviewer", "password": "pass12345", "email": "n@example.com"},
            format="json",
        )
        self.assertEqual(registered.status_code, 201, registered.data)

        token = self.client.post(
            "/api/token/", {"username": "newviewer", "password": "pass12345"}, format="json"
        )
        self.assertEqual(token.status_code, 200, token.data)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + token.data["access"])

        created = self.client.post(
            "/api/movies/", {"title": "Фильм новичка", "status": "soon", "duration": 95},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(Movie.objects.get(pk=created.data["id"]).author.username, "newviewer")

    def test_it_02_admin_creates_infrastructure_and_site_sees_it(self):
        self.client.force_authenticate(self.admin)
        cinema = self.client.post(
            "/api/cinemas/", {"name": "Новый кинотеатр", "address": "пр-т Мира"},
            format="json",
        )
        self.assertEqual(cinema.status_code, 201, cinema.data)
        hall = self.client.post(
            "/api/halls/",
            {
                "cinema": cinema.data["id"],
                "name": "Зал 1",
                "rows_count": 5,
                "seats_per_row": 10,
            },
            format="json",
        )
        self.assertEqual(hall.status_code, 201, hall.data)
        session = self.client.post(
            "/api/sessions/",
            {
                "movie": self.movie.pk,
                "hall": hall.data["id"],
                "starts_at": (timezone.now() + timedelta(days=2)).isoformat(),
                "price": "400.00",
            },
            format="json",
        )
        self.assertEqual(session.status_code, 201, session.data)
        self.assertEqual(session.data["movie_details"]["title"], self.movie.title)
        self.assertEqual(session.data["hall_details"]["name"], "Зал 1")

        self.client.force_authenticate(user=None)
        schedule = self.client.get("/sessions/", {"cinema": cinema.data["id"]})
        self.assertContains(schedule, "Новый кинотеатр")
        self.assertContains(schedule, self.movie.title)

    def test_it_03_booking_ticket_and_validation(self):
        self.client.force_authenticate(self.user)
        booking = self.client.post(
            "/api/bookings/", {"session": self.session.pk}, format="json"
        )
        self.assertEqual(booking.status_code, 201, booking.data)
        ticket_data = {
            "booking": booking.data["id"],
            "session": self.session.pk,
            "row": 2,
            "seat_number": 3,
            "price": "350.00",
        }
        self.assertEqual(
            self.client.post("/api/tickets/", ticket_data, format="json").status_code, 201
        )
        duplicate = self.client.post("/api/tickets/", ticket_data, format="json")
        self.assertEqual(duplicate.status_code, 400, duplicate.data)
        self.assertIn("seat_number", duplicate.data)

        self.assertEqual(len(self.client.get("/api/bookings/").json()), 1)
        self.client.force_authenticate(self.admin)
        self.assertEqual(len(self.client.get("/api/bookings/").json()), 1)
        self.assertEqual(len(self.client.get(f"/api/tickets/?session={self.session.pk}").json()), 1)

    def test_it_04_permissions_matrix(self):
        self.assertEqual(self.client.post("/api/movies/", {"title": "x"}).status_code, 401)

        self.client.force_authenticate(self.user)
        self.assertEqual(
            self.client.post("/api/cinemas/", {"name": "x", "address": "y"},
                             format="json").status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                "/api/sessions/",
                {
                    "movie": self.movie.pk,
                    "hall": self.hall.pk,
                    "starts_at": timezone.now() + timedelta(days=3),
                    "price": "300.00",
                },
                format="json",
            ).status_code,
            403,
        )
        self.assertEqual(self.client.get("/api/users/").status_code, 403)
        self.assertEqual(self.client.get("/api/stats/").status_code, 403)

        other = User.objects.create_user("guest", password="pass12345")
        other_booking = Booking.objects.create(user=other, session=self.session)
        denied = self.client.post(
            "/api/tickets/",
            {
                "booking": other_booking.pk,
                "session": self.session.pk,
                "row": 1,
                "seat_number": 1,
                "price": "350.00",
            },
            format="json",
        )
        self.assertEqual(denied.status_code, 403, denied.data)

        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/users/").status_code, 200)
        self.assertEqual(self.client.get("/api/stats/").status_code, 200)
        self.assertEqual(len(self.client.get("/api/bookings/").json()), 1)

    def test_it_05_api_filters(self):
        movies = self.client.get("/api/movies/", {"q": "Главный"})
        self.assertEqual([item["id"] for item in movies.json()], [self.movie.pk])
        self.assertEqual(
            [item["id"] for item in self.client.get("/api/movies/", {"status": "archive"}).json()],
            [self.other_movie.pk],
        )
        self.assertEqual(
            [item["id"] for item in self.client.get("/api/movies/", {"genre": self.genre.pk}).json()],
            [self.movie.pk],
        )
        self.assertEqual(
            [item["id"] for item in self.client.get("/api/movies/", {"tag": self.tag.pk}).json()],
            [self.movie.pk],
        )

        day = timezone.localtime(self.starts_at).date().isoformat()
        sessions = self.client.get("/api/sessions/", {"date": day, "cinema": self.cinema.pk})
        self.assertEqual([item["id"] for item in sessions.json()], [self.session.pk])
        self.assertEqual(
            self.client.get("/api/sessions/", {"date": "bad-date"}).json(), []
        )

    def test_tc_w01_browser_catalog_to_booking_flow(self):
        catalog = self.client.get("/", {"q": "Главный"})
        self.assertContains(catalog, self.movie.title)
        self.assertNotContains(catalog, self.other_movie.title)

        detail = self.client.get(f"/movies/{self.movie.pk}/")
        self.assertContains(detail, self.movie.title)
        self.assertContains(detail, self.cinema.name)
        self.assertContains(detail, str(self.session.price))

        schedule = self.client.get("/sessions/", {"movie": self.movie.pk})
        self.assertContains(schedule, self.movie.title)
        self.assertContains(schedule, self.hall.name)

        self.client.force_login(self.user)
        added = self.client.post(
            "/",
            {"title": "Сайтовый фильм", "status": "soon", "duration": 88},
        )
        self.assertRedirects(added, "/")
        self.assertTrue(Movie.objects.filter(title="Сайтовый фильм", author=self.user).exists())
