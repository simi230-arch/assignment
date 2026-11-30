from django.http import JsonResponse
from .rectangle import Rectangle


def rectangle_view(request):
    rectangle = Rectangle(length=10, width=5)
    iteration_results = []
    for item in rectangle:
        iteration_results.append(item)

    response_data = {
        'class': 'Rectangle',
        'length': rectangle.length,
        'width': rectangle.width,
        'iteration_output': iteration_results,
    }
    return JsonResponse(response_data, json_dumps_params={'indent': 2})
