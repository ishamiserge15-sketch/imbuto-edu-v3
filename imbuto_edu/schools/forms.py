from django import forms

from .models import School, SchoolRegistrationRequest, SchoolActivity


class SchoolRegistrationForm(forms.ModelForm):

    class Meta:

        model = SchoolRegistrationRequest

        fields = [
            "school_name",
            "district",
            "province",
            "school_type",
            "ownership",
            "contact_person",
            "email",
            "phone",
            "website",
            "message",
        ]

        widgets = {

            "school_name": forms.TextInput(
                attrs={
                    "placeholder": "Enter official school name"
                }
            ),

            "district": forms.TextInput(
                attrs={
                    "placeholder": "District"
                }
            ),

            "province": forms.TextInput(
                attrs={
                    "placeholder": "Province"
                }
            ),

            "school_type": forms.TextInput(
                attrs={
                    "placeholder": "e.g. Secondary, Primary, TVET"
                }
            ),

            "ownership": forms.TextInput(
                attrs={
                    "placeholder": "e.g. Public, Private"
                }
            ),

            "contact_person": forms.TextInput(
                attrs={
                    "placeholder": "Authorized contact person's name"
                }
            ),

            "email": forms.EmailInput(
                attrs={
                    "placeholder": "Official school email"
                }
            ),

            "phone": forms.TextInput(
                attrs={
                    "placeholder": "School phone number"
                }
            ),

            "website": forms.URLInput(
                attrs={
                    "placeholder": "https://example.com"
                }
            ),

            "message": forms.Textarea(
                attrs={
                    "placeholder": (
                        "Tell us anything important about "
                        "your school or registration request."
                    ),
                    "rows": 5,
                }
            ),
        }
class SchoolActivityForm(forms.ModelForm):

    class Meta:
        model = SchoolActivity

        fields = [
            "title",
            "description",
            "image",
            "activity_date",
        ]

        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "Event or news title"
                }
            ),

            "description": forms.Textarea(
                attrs={
                    "placeholder": "Write the event or news description...",
                    "rows": 7,
                }
            ),

            "activity_date": forms.DateInput(
                attrs={
                    "type": "date"
                }
            ),
        }        

class SchoolProfileForm(forms.ModelForm):
    """Fields a verified school may safely maintain on its public profile."""

    class Meta:
        model = School
        fields = [
            "name", "district", "province", "category",
            "school_type", "ownership", "school_fees",
            "email", "phone", "website", "description",
            "facilities", "subjects", "academic_performance", "image",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "facilities": forms.Textarea(attrs={"rows": 4}),
            "subjects": forms.Textarea(attrs={"rows": 4}),
            "academic_performance": forms.Textarea(attrs={"rows": 4}),
        }
