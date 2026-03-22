import base64
import json
import uuid
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.db.models import Count, Q
from django.templatetags.static import static
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .forms import ExpenseForm, OwnerProfileForm, VehicleForm
from .models import Booking, Expense, OwnerProfile, Vehicle, VehicleImage


def _partners_queryset():
    return (
        OwnerProfile.objects.annotate(
            total_vehicles=Count("vehicles", filter=Q(vehicles__is_verified=True)),
            cars_count=Count(
                "vehicles",
                filter=Q(vehicles__category=Vehicle.Category.CAR, vehicles__is_verified=True),
            ),
            bikes_count=Count(
                "vehicles",
                filter=Q(vehicles__category=Vehicle.Category.BIKE, vehicles__is_verified=True),
            ),
        )
        .filter(total_vehicles__gt=0, is_verified=True, user__is_active=True)
        .select_related("user")
        .order_by("-total_vehicles", "business_name")
    )


def _vehicle_image_url(vehicle):
    first_gallery_image = vehicle.images.first()
    if first_gallery_image:
        return first_gallery_image.image.url
    if vehicle.photo:
        return vehicle.photo.url
    if vehicle.photo_url:
        return vehicle.photo_url

    label = f"{vehicle.brand} {vehicle.name}".lower()

    # Match common names/brands to better default images.
    if any(token in label for token in ["bmw", "x7", "x5"]):
        return static("assets/BMW.png")
    if any(token in label for token in ["hunter", "enfield", "classic", "duke", "r15", "apache", "pulsar"]):
        return static("assets/hunter.png")
    if any(token in label for token in ["creta", "city", "verna", "baleno", "harrier", "xuv"]):
        return static("assets/hunter2.png")
    return static("assets/logo.jpg")


def home(request):
    return render(
        request,
        "Home_index.html",
        {
            "total_vehicles": Vehicle.objects.filter(
                is_verified=True,
                owner__is_verified=True,
                owner__user__is_active=True,
            ).count(),
            "total_partners": _partners_queryset().count(),
            "partners": _partners_queryset()[:6],
        },
    )


def cars_page(request):
    cars = Vehicle.objects.select_related("owner").prefetch_related("images").filter(
        category=Vehicle.Category.CAR,
        is_verified=True,
        owner__is_verified=True,
        owner__user__is_active=True,
    )
    for vehicle in cars:
        vehicle.display_image_url = _vehicle_image_url(vehicle)
        vehicle.gallery_urls = [img.image.url for img in vehicle.images.all()[:4]]
    return render(request, "Car.html", {"vehicles": cars})


def bikes_page(request):
    bikes = Vehicle.objects.select_related("owner").prefetch_related("images").filter(
        category=Vehicle.Category.BIKE,
        is_verified=True,
        owner__is_verified=True,
        owner__user__is_active=True,
    )
    for vehicle in bikes:
        vehicle.display_image_url = _vehicle_image_url(vehicle)
        vehicle.gallery_urls = [img.image.url for img in vehicle.images.all()[:4]]
    return render(request, "Bikes.html", {"vehicles": bikes})


def partners_page(request):
    return render(request, "AllPartners.html", {"partners": _partners_queryset()})


def my_bookings_page(request):
    return render(request, "MyBooking.html")


def profile_page(request):
    return render(request, "profile.html")


def login_page(request):
    return render(request, "login.html")


def signup_page(request):
    return render(request, "signup.html")


def book_now_page(request):
    return render(request, "Book_now.html")


def payment_page(request):
    return render(request, "payment.html")


def admin_login_page(request):
    if request.user.is_authenticated:
        return redirect("owner_dashboard")

    if request.method == "POST":
        username_or_email = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        user = authenticate(request, username=username_or_email, password=password)

        if user is None and "@" in username_or_email:
            existing_user = get_user_model().objects.filter(email__iexact=username_or_email).first()
            if existing_user:
                user = authenticate(request, username=existing_user.username, password=password)

        if user is None:
            messages.error(request, "Invalid username/email or password.")
        else:
            login(request, user)
            return redirect("owner_dashboard")

    return render(request, "admin/admin_login.html")


def admin_signup_page(request):
    if request.user.is_authenticated:
        return redirect("owner_dashboard")

    if request.method == "POST":
        shop_name = (request.POST.get("shop") or "").strip()
        owner_name = (request.POST.get("owner") or "").strip()
        email = (request.POST.get("email") or "").strip().lower()
        phone = (request.POST.get("phone") or "").strip()
        address = (request.POST.get("address") or "").strip()
        gst = (request.POST.get("gst") or "").strip()
        password = request.POST.get("password") or ""

        if not shop_name or not owner_name or not email or not password:
            messages.error(request, "Shop name, owner name, email and password are required.")
            return render(request, "admin/admin_signup.html")

        user_model = get_user_model()
        if user_model.objects.filter(email__iexact=email).exists():
            messages.error(request, "A user with this email already exists.")
            return render(request, "admin/admin_signup.html")

        base_username = "".join(ch for ch in owner_name.lower().replace(" ", "_") if ch.isalnum() or ch == "_")
        username = base_username or "shopkeeper"
        count = 1
        while user_model.objects.filter(username=username).exists():
            username = f"{base_username or 'shopkeeper'}{count}"
            count += 1

        user = user_model.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=owner_name,
        )
        OwnerProfile.objects.create(
            user=user,
            business_name=shop_name,
            phone_number=phone,
            address=address,
            license_number=gst,
            profile_photo_url=(request.POST.get("photo_url") or "").strip(),
        )
        messages.success(request, "Shopkeeper account created. Please login.")
        return redirect("admin_login_page")

    return render(request, "admin/admin_signup.html")


@login_required
def shopkeeper_logout(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("admin_login_page")


@login_required
def owner_dashboard_api(request):
    owner = get_object_or_404(OwnerProfile, user=request.user)
    data = {
        "owner": owner.business_name,
        "vehicles": owner.vehicles.count(),
        "active_bookings": owner.bookings.filter(status=Booking.Status.CONFIRMED).count(),
        "completed_bookings": owner.bookings.filter(status=Booking.Status.COMPLETED).count(),
        "total_revenue": float(owner.total_revenue),
        "total_expenses": float(owner.total_expenses),
        "total_profit": float(owner.total_profit),
    }
    return JsonResponse(data)


@login_required
def owner_dashboard(request):
    owner = OwnerProfile.objects.filter(user=request.user).first()
    active_rentals = (
        owner.bookings.select_related("vehicle")
        .filter(status=Booking.Status.CONFIRMED)
        .order_by("start_date")[:10]
        if owner
        else []
    )
    pending_bookings = (
        owner.bookings.select_related("vehicle")
        .filter(status=Booking.Status.PENDING)
        .order_by("-created_at")[:10]
        if owner
        else []
    )
    return render(
        request,
        "management/dashboard.html",
        {
            "owner": owner,
            "vehicles_count": owner.vehicles.count() if owner else 0,
            "active_bookings": (
                owner.bookings.filter(status=Booking.Status.CONFIRMED).count() if owner else 0
            ),
            "completed_bookings": (
                owner.bookings.filter(status=Booking.Status.COMPLETED).count() if owner else 0
            ),
            "total_revenue": owner.total_revenue if owner else Decimal("0.00"),
            "total_expenses": owner.total_expenses if owner else Decimal("0.00"),
            "total_profit": owner.total_profit if owner else Decimal("0.00"),
            "active_rentals_rows": active_rentals,
            "pending_bookings": pending_bookings,
        },
    )


@login_required
@require_POST
def booking_decision(request, booking_id):
    owner = get_object_or_404(OwnerProfile, user=request.user)
    booking = get_object_or_404(Booking, id=booking_id, owner=owner)
    decision = (request.POST.get("decision") or "").lower()

    if decision == "accept":
        booking.status = Booking.Status.CONFIRMED
        booking.vehicle.is_available = False
        booking.vehicle.save(update_fields=["is_available", "updated_at"])
        booking.save(update_fields=["status", "updated_at"])
        messages.success(request, "Booking accepted.")
    elif decision == "reject":
        booking.status = Booking.Status.CANCELLED
        booking.vehicle.is_available = True
        booking.vehicle.save(update_fields=["is_available", "updated_at"])
        booking.save(update_fields=["status", "updated_at"])
        messages.success(request, "Booking rejected.")
    else:
        messages.error(request, "Invalid booking action.")

    referer = request.META.get("HTTP_REFERER", "")
    if "/management/bookings/" in referer:
        return redirect("booking_manage")
    return redirect("owner_dashboard")


@login_required
def owner_profile_manage(request):
    owner = OwnerProfile.objects.filter(user=request.user).first()
    form = OwnerProfileForm(request.POST or None, request.FILES or None, instance=owner)
    if request.method == "POST" and form.is_valid():
        profile = form.save(commit=False)
        profile.user = request.user
        profile.save()
        messages.success(request, "Profile saved successfully.")
        return redirect("owner_profile_manage")
    return render(
        request,
        "management/profile_manage.html",
        {"form": form, "owner": owner},
    )


@login_required
def vehicle_manage(request):
    owner = OwnerProfile.objects.filter(user=request.user).first()
    if not owner:
        messages.error(request, "Create your owner profile first.")
        return redirect("owner_profile_manage")
    form = VehicleForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        vehicle = form.save(commit=False)
        vehicle.owner = owner
        vehicle.save()
        for uploaded in request.FILES.getlist("gallery_images"):
            VehicleImage.objects.create(vehicle=vehicle, image=uploaded)
        messages.success(request, "Vehicle added successfully.")
        return redirect("vehicle_manage")

    vehicles = owner.vehicles.prefetch_related("images").all()
    return render(
        request,
        "management/vehicle_manage.html",
        {"form": form, "vehicles": vehicles, "owner": owner},
    )


@login_required
def vehicle_edit(request, vehicle_id):
    owner = OwnerProfile.objects.filter(user=request.user).first()
    if not owner:
        messages.error(request, "Create your owner profile first.")
        return redirect("owner_profile_manage")

    vehicle = get_object_or_404(Vehicle.objects.prefetch_related("images"), id=vehicle_id, owner=owner)
    form = VehicleForm(request.POST or None, request.FILES or None, instance=vehicle)
    if request.method == "POST" and form.is_valid():
        form.save()
        for uploaded in request.FILES.getlist("gallery_images"):
            VehicleImage.objects.create(vehicle=vehicle, image=uploaded)
        messages.success(request, "Vehicle updated successfully.")
        return redirect("vehicle_manage")

    return render(
        request,
        "management/vehicle_edit.html",
        {"form": form, "vehicle": vehicle, "owner": owner},
    )


@login_required
@require_POST
def vehicle_delete(request, vehicle_id):
    owner = OwnerProfile.objects.filter(user=request.user).first()
    if not owner:
        messages.error(request, "Create your owner profile first.")
        return redirect("owner_profile_manage")

    vehicle = get_object_or_404(Vehicle, id=vehicle_id, owner=owner)
    vehicle.delete()
    messages.success(request, "Vehicle deleted.")
    return redirect("vehicle_manage")


@login_required
@require_POST
def vehicle_image_delete(request, image_id):
    owner = OwnerProfile.objects.filter(user=request.user).first()
    if not owner:
        messages.error(request, "Create your owner profile first.")
        return redirect("owner_profile_manage")

    image = get_object_or_404(VehicleImage.objects.select_related("vehicle"), id=image_id, vehicle__owner=owner)
    vehicle_id = image.vehicle_id
    image.delete()
    messages.success(request, "Vehicle image removed.")
    return redirect("vehicle_edit", vehicle_id=vehicle_id)


@login_required
def booking_manage(request):
    owner = OwnerProfile.objects.filter(user=request.user).first()
    if not owner:
        messages.error(request, "Create your owner profile first.")
        return redirect("owner_profile_manage")
    bookings = owner.bookings.select_related("vehicle").order_by("-created_at")
    return render(
        request,
        "management/booking_manage.html",
        {"bookings": bookings, "owner": owner},
    )


@login_required
def expense_manage(request):
    owner = OwnerProfile.objects.filter(user=request.user).first()
    if not owner:
        messages.error(request, "Create your owner profile first.")
        return redirect("owner_profile_manage")
    form = ExpenseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        expense = form.save(commit=False)
        expense.owner = owner
        expense.save()
        messages.success(request, "Expense added successfully.")
        return redirect("expense_manage")

    expenses = owner.expenses.all()
    return render(
        request,
        "management/expense_manage.html",
        {
            "form": form,
            "expenses": expenses,
            "owner": owner,
            "total_revenue": owner.total_revenue,
            "total_expenses": owner.total_expenses,
            "total_profit": owner.total_profit,
        },
    )


@require_GET
def vehicle_list(request):
    vehicles = Vehicle.objects.select_related("owner").prefetch_related("images").filter(
        is_verified=True,
        owner__is_verified=True,
        owner__user__is_active=True,
    )
    data = [
        {
            "id": vehicle.id,
            "category": vehicle.category,
            "name": vehicle.name,
            "brand": vehicle.brand,
            "model_year": vehicle.model_year,
            "registration_number": vehicle.registration_number,
            "rent_per_day": float(vehicle.rent_per_day),
            "is_available": vehicle.is_available,
            "owner": vehicle.owner.business_name,
            "photo_url": vehicle.photo_url,
            "photo": vehicle.photo.url if vehicle.photo else "",
            "gallery_images": [img.image.url for img in vehicle.images.all()],
            "owner_photo_url": vehicle.owner.profile_photo_url,
            "owner_photo": vehicle.owner.profile_photo.url if vehicle.owner.profile_photo else "",
            "display_image_url": _vehicle_image_url(vehicle),
        }
        for vehicle in vehicles
    ]
    return JsonResponse({"results": data})


@require_GET
def booking_list(request):
    bookings = Booking.objects.select_related("vehicle", "owner").all()
    data = [
        {
            "id": booking.id,
            "customer_name": booking.customer_name,
            "customer_phone": booking.customer_phone,
            "customer_email": booking.customer_email,
            "customer_address": booking.customer_address,
            "customer_lpu_id": booking.customer_lpu_id,
            "customer_license_number": booking.customer_license_number,
            "customer_age": booking.customer_age,
            "driving_license_doc": booking.driving_license_doc.url if booking.driving_license_doc else "",
            "student_id_doc": booking.student_id_doc.url if booking.student_id_doc else "",
            "vehicle": str(booking.vehicle),
            "owner": booking.owner.business_name,
            "start_date": booking.start_date.isoformat(),
            "end_date": booking.end_date.isoformat(),
            "total_price": float(booking.total_price),
            "remaining_amount": float(booking.remaining_amount),
            "status": booking.status,
        }
        for booking in bookings
    ]
    return JsonResponse({"results": data})


def _parse_money(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return amount if amount >= 0 else None


def _decode_data_url_file(data_url, prefix):
    if not data_url or not isinstance(data_url, str) or ";base64," not in data_url:
        return None

    header, encoded = data_url.split(";base64,", 1)
    mime = header.split(":", 1)[-1].lower()
    extension = "bin"
    if mime in {"image/jpeg", "image/jpg"}:
        extension = "jpg"
    elif mime == "image/png":
        extension = "png"
    elif mime == "application/pdf":
        extension = "pdf"

    try:
        decoded = base64.b64decode(encoded)
    except (ValueError, TypeError):
        return None

    filename = f"{prefix}_{uuid.uuid4().hex[:12]}.{extension}"
    return ContentFile(decoded, name=filename)


@csrf_exempt
@require_POST
def add_expense(request):
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return HttpResponseBadRequest("Invalid JSON body.")

    owner_id = payload.get("owner_id")
    title = payload.get("title")
    amount = _parse_money(payload.get("amount"))

    if not owner_id or not title or amount is None:
        return HttpResponseBadRequest("owner_id, title and a valid amount are required.")

    owner = get_object_or_404(OwnerProfile, id=owner_id)
    expense = Expense.objects.create(
        owner=owner,
        title=title,
        amount=amount,
        notes=payload.get("notes", ""),
    )

    return JsonResponse(
        {
            "id": expense.id,
            "owner": owner.business_name,
            "title": expense.title,
            "amount": float(expense.amount),
            "spent_on": expense.spent_on.isoformat(),
        },
        status=201,
    )


@csrf_exempt
@require_POST
def create_booking(request):
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return HttpResponseBadRequest("Invalid JSON body.")

    vehicle_id = payload.get("vehicle_id")
    customer_name = (payload.get("customer_name") or "").strip()
    customer_phone = (payload.get("customer_phone") or "").strip()
    customer_email = (payload.get("customer_email") or "").strip()
    customer_address = (payload.get("customer_address") or "").strip()
    customer_lpu_id = (payload.get("customer_lpu_id") or "").strip()
    customer_license_number = (payload.get("customer_license_number") or "").strip()
    customer_age = payload.get("customer_age")
    start_date = payload.get("start_date")
    end_date = payload.get("end_date")
    total_price = _parse_money(payload.get("total_price"))
    driving_license_doc = _decode_data_url_file(payload.get("driving_license_doc"), "license")
    student_id_doc = _decode_data_url_file(payload.get("student_id_doc"), "student_id")

    if isinstance(customer_age, str):
        customer_age = customer_age.strip()
    if customer_age in ("", None):
        customer_age = None
    else:
        try:
            customer_age = int(customer_age)
        except (TypeError, ValueError):
            return HttpResponseBadRequest("customer_age must be a valid number.")

    if (
        not vehicle_id
        or not customer_name
        or not customer_phone
        or not customer_email
        or not customer_address
        or not customer_lpu_id
        or not customer_license_number
        or customer_age is None
        or not start_date
        or not end_date
        or total_price is None
        or driving_license_doc is None
        or student_id_doc is None
    ):
        return HttpResponseBadRequest("Complete profile and both documents are required before booking.")

    vehicle = get_object_or_404(
        Vehicle.objects.select_related("owner"),
        id=vehicle_id,
        is_verified=True,
        owner__is_verified=True,
        owner__user__is_active=True,
    )

    if not vehicle.is_available:
        return HttpResponseBadRequest("Vehicle is not available.")

    booking = Booking.objects.create(
        customer_name=customer_name,
        customer_phone=customer_phone,
        customer_email=customer_email,
        customer_address=customer_address,
        customer_lpu_id=customer_lpu_id,
        customer_license_number=customer_license_number,
        customer_age=customer_age,
        owner=vehicle.owner,
        vehicle=vehicle,
        start_date=start_date,
        end_date=end_date,
        total_price=total_price,
        status=Booking.Status.PENDING,
        driving_license_doc=driving_license_doc,
        student_id_doc=student_id_doc,
    )

    return JsonResponse(
        {
            "id": booking.id,
            "status": booking.status,
            "vehicle": f"{vehicle.brand} {vehicle.name}",
        },
        status=201,
    )
