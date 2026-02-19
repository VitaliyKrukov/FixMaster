from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.exceptions import PermissionDenied
from .models import Request
from users.models import User


def check_dispatcher(user):
    if not user.is_authenticated or not user.is_dispatcher():
        raise PermissionDenied("Доступ только для диспетчеров")


def check_master(user):
    if not user.is_authenticated or not user.is_master():
        raise PermissionDenied("Доступ только для мастеров")


@login_required
def dashboard(request):
    """Главная панель - перенаправляет в соответствующую роль"""
    if request.user.is_dispatcher():
        return redirect('requests:dispatcher_panel')
    elif request.user.is_master():
        return redirect('requests:master_panel')
    else:
        messages.error(request, "У вас нет доступа к системе")
        return redirect('login')


@login_required
def create_request(request):
    if request.method == 'POST':
        try:
            new_request = Request.objects.create(
                client_name=request.POST['client_name'],
                phone=request.POST['phone'],
                address=request.POST['address'],
                problem_text=request.POST['problem_text'],
                status=Request.Status.NEW
            )
            messages.success(request, f'Заявка #{new_request.id} создана')
            return redirect('requests:dashboard')
        except KeyError as e:
            messages.error(request, f'Заполните все поля: {e}')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')

    return render(request, 'requests/create_request.html')


@login_required
def dispatcher_panel(request):
    try:
        check_dispatcher(request.user)
    except PermissionDenied:
        messages.error(request, 'Доступ запрещен')
        return redirect('requests:dashboard')

    status_filter = request.GET.get('status', '')
    requests_list = Request.objects.all()
    if status_filter:
        requests_list = requests_list.filter(status=status_filter)

    masters = User.objects.filter(role='master')

    return render(request, 'requests/dispatcher_panel.html', {
        'requests': requests_list,
        'masters': masters,
        'current_filter': status_filter,
        'status_choices': Request.Status.choices,
    })


@login_required
def master_panel(request):
    try:
        check_master(request.user)
    except PermissionDenied:
        messages.error(request, 'Доступ запрещен')
        return redirect('requests:dashboard')

    requests_list = Request.objects.filter(assigned_to=request.user)
    return render(request, 'requests/master_panel.html', {'requests': requests_list})


@login_required
@require_http_methods(['POST'])
def assign_master(request, request_id):
    try:
        check_dispatcher(request.user)
        repair_request = get_object_or_404(Request, id=request_id)

        if not repair_request.can_be_assigned():
            return JsonResponse({'error': 'Нельзя назначить мастера'}, status=400)

        master_id = request.POST.get('master_id')
        if not master_id:
            return JsonResponse({'error': 'Выберите мастера'}, status=400)

        master = get_object_or_404(User, id=master_id, role='master')

        with transaction.atomic():
            repair_request.assigned_to = master
            repair_request.status = Request.Status.ASSIGNED
            repair_request.save()

        return JsonResponse({'success': True})
    except PermissionDenied as e:
        return JsonResponse({'error': str(e)}, status=403)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(['POST'])
def take_request(request, request_id):
    try:
        check_master(request.user)

        with transaction.atomic():
            repair_request = Request.objects.select_for_update().get(id=request_id)

            if not repair_request.can_be_taken_by(request.user):
                return JsonResponse({'error': 'Нельзя взять в работу'}, status=400)

            repair_request.status = Request.Status.IN_PROGRESS
            repair_request.save()

            return JsonResponse({'success': True})
    except Request.DoesNotExist:
        return JsonResponse({'error': 'Заявка не найдена'}, status=404)
    except PermissionDenied as e:
        return JsonResponse({'error': str(e)}, status=403)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(['POST'])
def complete_request(request, request_id):
    try:
        check_master(request.user)

        with transaction.atomic():
            repair_request = Request.objects.select_for_update().get(id=request_id)

            if not repair_request.can_be_completed_by(request.user):
                return JsonResponse({'error': 'Нельзя завершить'}, status=400)

            repair_request.status = Request.Status.DONE
            repair_request.save()

            return JsonResponse({'success': True})
    except Request.DoesNotExist:
        return JsonResponse({'error': 'Заявка не найдена'}, status=404)
    except PermissionDenied as e:
        return JsonResponse({'error': str(e)}, status=403)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(['POST'])
def cancel_request(request, request_id):
    try:
        check_dispatcher(request.user)

        with transaction.atomic():
            repair_request = Request.objects.select_for_update().get(id=request_id)

            if not repair_request.can_be_canceled_by(request.user):
                return JsonResponse({'error': 'Нельзя отменить'}, status=400)

            repair_request.status = Request.Status.CANCELED
            repair_request.assigned_to = None
            repair_request.save()

            return JsonResponse({'success': True})
    except Request.DoesNotExist:
        return JsonResponse({'error': 'Заявка не найдена'}, status=404)
    except PermissionDenied as e:
        return JsonResponse({'error': str(e)}, status=403)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def get_request_status(request, request_id):
    repair_request = get_object_or_404(Request, id=request_id)
    return JsonResponse({
        'id': repair_request.id,
        'status': repair_request.status,
        'status_display': repair_request.get_status_display(),
        'assigned_to': repair_request.assigned_to.username if repair_request.assigned_to else None
    })