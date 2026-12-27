from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count, F, ExpressionWrapper, IntegerField, FloatField
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from datetime import timedelta
from django.utils import timezone

from .forms import SchoolRegistrationForm, SchoolActivityForm, SchoolProfileForm

from .models import (
    School,
    Sport,
    SchoolSport,
    Competition,
    SchoolCompetition,
    Career,
    TVETProgram,
    SchoolAccount,
    SchoolRegistrationRequest,
    SchoolVerification,
    SchoolActivity,
    Opportunity,
)


# ==========================================================
# HOME
# ==========================================================

def home(request):
    schools = School.objects.all().order_by("name")[:6]

    school_count = School.objects.count()

    district_count = (
        School.objects
        .exclude(district__isnull=True)
        .exclude(district="")
        .values("district")
        .distinct()
        .count()
    )

    competition_count = Competition.objects.count()
    sport_count = Sport.objects.count()

    return render(
        request,
        "index.html",
        {
            "schools": schools,
            "school_count": school_count,
            "district_count": district_count,
            "competition_count": competition_count,
            "sport_count": sport_count,
        },
    )


# ==========================================================
# EXPLORE SCHOOLS
# ==========================================================

def schools_page(request):
    schools = School.objects.all().order_by("name")

    search = request.GET.get("search", "").strip()
    district = request.GET.get("district", "").strip()
    school_type = request.GET.get("school_type", "").strip()
    ownership = request.GET.get("ownership", "").strip()

    if search:
        search_words = search.split()

        for word in search_words:
            schools = schools.filter(
                Q(name__icontains=word)
                | Q(district__icontains=word)
                | Q(province__icontains=word)
                | Q(description__icontains=word)
                | Q(school_type__icontains=word)
                | Q(ownership__icontains=word)
            )

    if district:
        schools = schools.filter(district__iexact=district)

    if school_type:
        schools = schools.filter(school_type__iexact=school_type)

    if ownership:
        schools = schools.filter(ownership__iexact=ownership)

    districts = (
        School.objects
        .exclude(district__isnull=True)
        .exclude(district="")
        .values_list("district", flat=True)
        .distinct()
        .order_by("district")
    )

    school_types = (
        School.objects
        .exclude(school_type__isnull=True)
        .exclude(school_type="")
        .values_list("school_type", flat=True)
        .distinct()
        .order_by("school_type")
    )

    ownerships = (
        School.objects
        .exclude(ownership__isnull=True)
        .exclude(ownership="")
        .values_list("ownership", flat=True)
        .distinct()
        .order_by("ownership")
    )

    paginator = Paginator(schools, 12)
    page_number = request.GET.get("page")
    schools_page_obj = paginator.get_page(page_number)

    return render(
        request,
        "schools.html",
        {
            "schools": schools_page_obj,
            "page_obj": schools_page_obj,
            "search": search,
            "district": district,
            "school_type": school_type,
            "ownership": ownership,
            "districts": districts,
            "school_types": school_types,
            "ownerships": ownerships,
        },
    )


# ==========================================================
# SCHOOL DETAIL
# ==========================================================

def school_detail(request, school_id):
    school = get_object_or_404(School, id=school_id)

    school_sports = (
        SchoolSport.objects
        .filter(school=school)
        .select_related("sport")
    )

    school_competitions = (
        SchoolCompetition.objects
        .filter(school=school)
        .select_related("competition")
        .order_by("-year", "position")
    )

    activities = (
        SchoolActivity.objects
        .filter(
            school=school,
            is_published=True,
        )
        .order_by("-activity_date", "-created_at")
    )

    return render(
        request,
        "school_detail.html",
        {
            "school": school,
            "school_sports": school_sports,
            "school_competitions": school_competitions,
            "activities": activities,
        },
    )


# ==========================================================
# COMPARE SCHOOLS
# ==========================================================

def compare_schools(request):
    selected_ids = request.GET.getlist("compare")

    selected_schools = School.objects.filter(
        id__in=selected_ids
    ).order_by("name")

    all_schools = School.objects.all().order_by("name")

    comparison_error = None

    if len(selected_ids) > 4:
        comparison_error = "You can compare up to 4 schools at a time."

        selected_ids = selected_ids[:4]

        selected_schools = School.objects.filter(
            id__in=selected_ids
        ).order_by("name")

    if not selected_ids:
        comparison_error = None

    return render(
        request,
        "compare_schools.html",
        {
            "schools": all_schools,
            "selected_schools": selected_schools,
            "selected_ids": selected_ids,
            "comparison_error": comparison_error,
        },
    )


# ==========================================================
# TOP SCHOOLS
# ==========================================================

def top_schools(request):
    """Display transparent discovery rankings based on admin-entered scores."""
    ranking = request.GET.get("ranking", "overall").strip().lower()
    valid_rankings = {"overall", "academic", "sports", "innovation"}
    if ranking not in valid_rankings:
        ranking = "overall"

    schools = School.objects.all()

    if ranking == "academic":
        schools = schools.order_by("-academic_score", "name")
    elif ranking == "sports":
        schools = schools.order_by("-sports_score", "name")
    elif ranking == "innovation":
        schools = schools.order_by("-innovation_score", "name")
    else:
        # Overall score: academic performance is weighted twice.
        # Each input score is expected to be on a 0-100 scale.
        schools = schools.annotate(
            overall_score=ExpressionWrapper(
                F("academic_score") * 2 + F("sports_score") + F("innovation_score"),
                output_field=IntegerField(),
            )
        ).annotate(
            overall_percent=ExpressionWrapper(
                F("overall_score") / 4.0,
                output_field=FloatField(),
            )
        ).order_by("-overall_score", "name")

    return render(
        request,
        "top_schools.html",
        {
            "schools": schools,
            "ranking": ranking,
        },
    )


# ==========================================================
# SPORTS
# ==========================================================

def sports(request):
    sports_list = (
        Sport.objects
        .all()
        .order_by("name")
    )

    school_sports = (
        SchoolSport.objects
        .select_related("school", "sport")
        .order_by("sport__name", "school__name")
    )

    selected_sport = request.GET.get("sport", "").strip()

    if selected_sport:
        school_sports = school_sports.filter(
            sport_id=selected_sport
        )

    return render(
        request,
        "sports.html",
        {
            "sports": sports_list,
            "school_sports": school_sports,
            "selected_sport": selected_sport,
        },
    )


# ==========================================================
# COMPETITIONS
# ==========================================================

def competitions(request):
    competitions_list = (
        Competition.objects
        .annotate(
            school_entry_count=Count(
                "participating_schools"
            )
        )
        .all()
        .order_by("name")
    )

    school_competitions = (
        SchoolCompetition.objects
        .select_related(
            "school",
            "competition",
        )
        .all()
        .order_by(
            "competition__name",
            "-year",
            "position",
        )
    )

    selected_competition = request.GET.get(
        "competition",
        "",
    ).strip()

    if selected_competition:
        school_competitions = school_competitions.filter(
            competition_id=selected_competition
        )

    return render(
        request,
        "competitions.html",
        {
            "competitions": competitions_list,
            "school_competitions": school_competitions,
            "selected_competition": selected_competition,
        },
    )


# ==========================================================
# COMPETITION DETAIL
# ==========================================================

def competition_detail(request, competition_id):
    competition = get_object_or_404(
        Competition,
        id=competition_id,
        publication_status="published",
    )

    participating_schools = (
        SchoolCompetition.objects
        .filter(competition=competition)
        .select_related("school")
        .order_by("-year", "position")
    )

    gallery = (
        competition.gallery
        .all()
        .order_by("-created_at")
    )

    documents = (
        competition.documents
        .all()
        .order_by("-created_at")
    )

    return render(
        request,
        "competition_detail.html",
        {
            "competition": competition,
            "participating_schools": participating_schools,
            "gallery": gallery,
            "documents": documents,
        },
    )


# ==========================================================
# CAREERS & TVET
# ==========================================================

def careers(request):
    search = request.GET.get(
        "search",
        "",
    ).strip()

    careers_list = (
        Career.objects
        .all()
        .order_by("name")
    )

    tvet_programs = (
        TVETProgram.objects
        .all()
        .order_by("name")
    )

    if search:
        search_words = search.split()

        for word in search_words:
            careers_list = careers_list.filter(
                Q(name__icontains=word)
                | Q(category__icontains=word)
                | Q(description__icontains=word)
                | Q(subjects__icontains=word)
                | Q(skills__icontains=word)
            )

        for word in search_words:
            tvet_programs = tvet_programs.filter(
                Q(name__icontains=word)
                | Q(institution__icontains=word)
                | Q(category__icontains=word)
                | Q(description__icontains=word)
                | Q(entry_requirements__icontains=word)
                | Q(duration__icontains=word)
            )

    career_categories = (
        Career.objects
        .exclude(category="")
        .values_list(
            "category",
            flat=True,
        )
        .distinct()
        .order_by("category")
    )

    tvet_categories = (
        TVETProgram.objects
        .exclude(category="")
        .values_list(
            "category",
            flat=True,
        )
        .distinct()
        .order_by("category")
    )

    return render(
        request,
        "careers.html",
        {
            "careers": careers_list,
            "tvet_programs": tvet_programs,
            "career_categories": career_categories,
            "tvet_categories": tvet_categories,
            "search": search,
        },
    )


# ==========================================================
# SCHOOL REGISTRATION
# ==========================================================

def register_school(request):
    if request.method == "POST":
        form = SchoolRegistrationForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                (
                    "Your school registration request "
                    "has been submitted successfully. "
                    "Our team will review it."
                ),
            )

            return redirect(
                "registration_success"
            )

    else:
        form = SchoolRegistrationForm()

    return render(
        request,
        "register_school.html",
        {
            "form": form,
        },
    )


# ==========================================================
# REGISTRATION SUCCESS
# ==========================================================

def registration_success(request):
    return render(
        request,
        "registration_success.html",
    )


# ==========================================================
# SCHOOL LOGIN
# ==========================================================

def school_login(request):
    if request.user.is_authenticated:
        try:
            request.user.school_account
            return redirect("school_dashboard")
        except SchoolAccount.DoesNotExist:
            pass

    if request.method == "POST":
        email = request.POST.get(
            "email",
            "",
        ).strip()

        password = request.POST.get(
            "password",
            "",
        )

        try:
            school_account = (
                SchoolAccount.objects
                .select_related(
                    "school",
                    "user",
                )
                .get(
                    email__iexact=email
                )
            )
        except SchoolAccount.DoesNotExist:
            messages.error(
                request,
                "No school account was found with that email.",
            )

            return render(
                request,
                "school_login.html",
            )

        if not school_account.user:
            messages.error(
                request,
                (
                    "This school account has not "
                    "been activated yet. Please wait "
                    "for administrator approval."
                ),
            )

            return render(
                request,
                "school_login.html",
            )

        user = authenticate(
            request,
            username=school_account.user.username,
            password=password,
        )

        if user is not None:
            if school_account.status in [
                "rejected",
                "suspended",
            ]:
                messages.error(
                    request,
                    "This school account is not currently active.",
                )

                return render(
                    request,
                    "school_login.html",
                )

            login(
                request,
                user,
            )

            return redirect(
                "school_dashboard"
            )

        messages.error(
            request,
            "Invalid email or password.",
        )

    return render(
        request,
        "school_login.html",
    )


# ==========================================================
# SCHOOL DASHBOARD
# ==========================================================

@login_required(login_url="school_login")
def school_dashboard(request):
    try:
        school_account = (
            SchoolAccount.objects
            .select_related(
                "school",
                "user",
            )
            .get(
                user=request.user
            )
        )

    except SchoolAccount.DoesNotExist:
        messages.error(
            request,
            "Your account is not connected to a school.",
        )

        logout(request)

        return redirect(
            "school_login"
        )

    school = school_account.school

    activities = (
        SchoolActivity.objects
        .filter(school=school)
        .order_by(
            "-activity_date",
            "-created_at",
        )
    )

    activity_total = activities.count()
    activity_published = activities.filter(is_published=True).count()
    activity_pending = activities.filter(is_published=False).count()

    return render(
        request,
        "school_dashboard.html",
        {
            "school_account": school_account,
            "school": school,
            "activities": activities,
            "activity_total": activity_total,
            "activity_published": activity_published,
            "activity_pending": activity_pending,
        },
    )


# ==========================================================
# CREATE SCHOOL ACTIVITY
# ==========================================================

@login_required(login_url="school_login")
def create_school_activity(request):
    try:
        school_account = (
            SchoolAccount.objects
            .select_related("school")
            .get(
                user=request.user
            )
        )

    except SchoolAccount.DoesNotExist:
        messages.error(
            request,
            "Your account is not connected to a school.",
        )

        return redirect(
            "school_login"
        )

    if request.method == "POST":
        form = SchoolActivityForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():
            activity = form.save(
                commit=False
            )

            activity.school = school_account.school

            # Activities created by schools remain
            # unpublished until approved in admin.
            activity.is_published = False

            activity.save()

            messages.success(
                request,
                (
                    "Your activity was submitted "
                    "successfully and is waiting for publication."
                ),
            )

            return redirect(
                "school_dashboard"
            )

    else:
        form = SchoolActivityForm()

    return render(
        request,
        "create_school_activity.html",
        {
            "form": form,
            "school": school_account.school,
        },
    )


# ==========================================================
# EDIT SCHOOL ACTIVITY
# ==========================================================

@login_required(login_url="school_login")
def edit_school_activity(request, activity_id):
    """Edit only an activity owned by the signed-in verified school.

    Any edited post is returned to the review queue so changes to already
    published public content are checked before appearing again.
    """
    school_account = get_object_or_404(
        SchoolAccount.objects.select_related("school"),
        user=request.user,
        status="verified",
    )
    activity = get_object_or_404(
        SchoolActivity,
        pk=activity_id,
        school=school_account.school,
    )

    if request.method == "POST":
        form = SchoolActivityForm(request.POST, request.FILES, instance=activity)
        if form.is_valid():
            updated_activity = form.save(commit=False)
            updated_activity.school = school_account.school
            updated_activity.is_published = False
            updated_activity.save()
            messages.success(
                request,
                "Your changes were saved and the activity was sent for review.",
            )
            return redirect("school_dashboard")
    else:
        form = SchoolActivityForm(instance=activity)

    return render(request, "edit_school_activity.html", {
        "form": form,
        "school": school_account.school,
        "activity": activity,
    })


# ==========================================================
# DELETE SCHOOL ACTIVITY
# ==========================================================

@login_required(login_url="school_login")
def delete_school_activity(request, activity_id):
    """Delete an activity only through a POST request by its owning school."""
    if request.method != "POST":
        return redirect("school_dashboard")

    school_account = get_object_or_404(
        SchoolAccount,
        user=request.user,
        status="verified",
    )
    activity = get_object_or_404(
        SchoolActivity,
        pk=activity_id,
        school=school_account.school,
    )
    activity_title = activity.title
    activity.delete()
    messages.success(request, f'"{activity_title}" was deleted.')
    return redirect("school_dashboard")


# ==========================================================
# SCHOOL LOGOUT
# ==========================================================

@login_required(login_url="school_login")
def school_logout(request):
    logout(request)

    messages.success(
        request,
        "You have been logged out successfully.",
    )

    return redirect(
        "school_login"
    )


# ==========================================================
# EVENTS & NEWS
# ==========================================================

def events_news(request):
    events = (
        SchoolActivity.objects
        .filter(
            is_published=True
        )
        .select_related("school")
        .order_by(
            "-activity_date",
            "-created_at",
        )
    )

    events_page = Paginator(events, 9).get_page(request.GET.get("page"))
    return render(
        request,
        "events_news.html",
        {
            "events": events_page,
            "page_obj": events_page,
        },
    )


# ==========================================================
# EVENT DETAIL
# ==========================================================

def event_detail(request, event_id):
    event = get_object_or_404(
        SchoolActivity.objects.select_related(
            "school"
        ),
        id=event_id,
        is_published=True,
    )

    return render(
        request,
        "event_detail.html",
        {
            "event": event,
        },
    )
# ==========================================================
# OPPORTUNITIES
# ==========================================================

def opportunities(request):

    search = request.GET.get("search", "").strip()
    category = request.GET.get("category", "").strip()

    opportunities_list = (
        Opportunity.objects
        .filter(is_published=True)
        .order_by(
            "-is_featured",
            "deadline",
            "-created_at",
        )
    )

    if search:
        opportunities_list = opportunities_list.filter(
            Q(title__icontains=search)
            | Q(organization__icontains=search)
            | Q(description__icontains=search)
            | Q(eligibility__icontains=search)
        )

    if category:
        opportunities_list = opportunities_list.filter(
            category=category
        )

    opportunity_categories = (
        Opportunity.objects
        .filter(is_published=True)
        .exclude(category="")
        .values_list("category", flat=True)
        .distinct()
        .order_by("category")
    )

    opportunities_page = Paginator(opportunities_list, 9).get_page(request.GET.get("page"))

    return render(
        request,
        "opportunities.html",
        {
            "opportunities": opportunities_page,
            "page_obj": opportunities_page,
            "opportunity_categories": opportunity_categories,
            "search": search,
            "selected_category": category,
        },
    )


def opportunity_detail(request, opportunity_id):

    opportunity = get_object_or_404(
        Opportunity,
        id=opportunity_id,
        is_published=True,
    )

    return render(
        request,
        "opportunity_detail.html",
        {
            "opportunity": opportunity,
        },
    )

# ==========================================================
# SCHOOL PROFILE MANAGEMENT
# ==========================================================

@login_required(login_url="school_login")
def edit_school_profile(request):
    """Allow only an active, verified school account to edit its profile."""
    school_account = get_object_or_404(
        SchoolAccount.objects.select_related("school"),
        user=request.user,
        status="verified",
    )
    school = school_account.school

    if request.method == "POST":
        form = SchoolProfileForm(request.POST, request.FILES, instance=school)
        if form.is_valid():
            form.save()
            messages.success(request, "Your school profile was updated successfully.")
            return redirect("school_dashboard")
    else:
        form = SchoolProfileForm(instance=school)

    return render(request, "edit_school_profile.html", {
        "form": form,
        "school": school,
    })


# ==========================================================
# PLATFORM ANALYTICS (STAFF ONLY)
# ==========================================================

@staff_member_required(login_url="admin:login")
def platform_analytics(request):
    """Show database-backed platform activity summaries to staff users."""
    today = timezone.localdate()
    six_months_ago = today.replace(day=1)
    for _ in range(5):
        six_months_ago = (six_months_ago - timedelta(days=1)).replace(day=1)

    schools_total = School.objects.count()
    accounts_total = SchoolAccount.objects.count()
    verified_accounts = SchoolAccount.objects.filter(status="verified").count()
    pending_registrations = SchoolRegistrationRequest.objects.filter(status="pending").count()
    activities_total = SchoolActivity.objects.count()
    activities_published = SchoolActivity.objects.filter(is_published=True).count()
    activities_pending = SchoolActivity.objects.filter(is_published=False).count()
    opportunities_total = Opportunity.objects.count()
    opportunities_published = Opportunity.objects.filter(is_published=True).count()
    competitions_total = Competition.objects.count()

    monthly_activity_rows = (
        SchoolActivity.objects
        .filter(created_at__date__gte=six_months_ago)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
    )
    monthly_registration_rows = (
        SchoolRegistrationRequest.objects
        .filter(created_at__date__gte=six_months_ago)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
    )

    def month_key(value):
        return value.strftime("%Y-%m") if value else ""

    activity_by_month = {month_key(row["month"]): row["total"] for row in monthly_activity_rows}
    registrations_by_month = {month_key(row["month"]): row["total"] for row in monthly_registration_rows}
    month_starts = []
    cursor = six_months_ago
    for _ in range(6):
        month_starts.append(cursor)
        cursor = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)

    monthly_data = []
    for month in month_starts:
        key = month.strftime("%Y-%m")
        monthly_data.append({
            "label": month.strftime("%b %Y"),
            "activities": activity_by_month.get(key, 0),
            "registrations": registrations_by_month.get(key, 0),
        })

    province_rows = (
        School.objects.exclude(province="")
        .values("province").annotate(total=Count("id"))
        .order_by("-total", "province")[:8]
    )
    district_count = (
        School.objects.exclude(district="")
        .values("district").distinct().count()
    )
    verification_counts = {
        "pending": SchoolVerification.objects.filter(status="pending").count(),
        "approved": SchoolVerification.objects.filter(status="approved").count(),
        "needs_update": SchoolVerification.objects.filter(status="needs_update").count(),
        "rejected": SchoolVerification.objects.filter(status="rejected").count(),
    }
    max_month_value = max(
        [1] + [max(item["activities"], item["registrations"]) for item in monthly_data]
    )
    for item in monthly_data:
        item["activity_width"] = round(item["activities"] / max_month_value * 100)
        item["registration_width"] = round(item["registrations"] / max_month_value * 100)

    return render(request, "platform_analytics.html", {
        "today": today,
        "schools_total": schools_total,
        "accounts_total": accounts_total,
        "verified_accounts": verified_accounts,
        "pending_registrations": pending_registrations,
        "activities_total": activities_total,
        "activities_published": activities_published,
        "activities_pending": activities_pending,
        "opportunities_total": opportunities_total,
        "opportunities_published": opportunities_published,
        "competitions_total": competitions_total,
        "district_count": district_count,
        "province_rows": province_rows,
        "verification_counts": verification_counts,
        "monthly_data": monthly_data,
    })
