from collections.abc import Iterable, Iterator
from django.test import TestCase, Client
from .rectangle import Rectangle


class RectangleTest(TestCase):
    def test_initialization_stores_length_and_width(self):
        rect = Rectangle(10, 5)
        self.assertEqual(rect.length, 10)
        self.assertEqual(rect.width, 5)

    def test_rectangle_is_iterable(self):
        rect = Rectangle(15, 8)
        self.assertTrue(isinstance(rect, Iterable))

    def test_iterator_protocol_methods(self):
        rect = Rectangle(20, 10)
        iterator = iter(rect)
        self.assertTrue(isinstance(iterator, Iterator))
        first_item = next(iterator)
        self.assertEqual(first_item, {'length': 20})
        second_item = next(iterator)
        self.assertEqual(second_item, {'width': 10})
        with self.assertRaises(StopIteration):
            next(iterator)

    def test_for_loop_iteration_output(self):
        rect = Rectangle(10, 5)
        output = [item for item in rect]
        expected_output = [
            {'length': 10},
            {'width': 5}
        ]
        self.assertEqual(output, expected_output)
        self.assertEqual(len(output), 2)

    def test_multiple_iterations_produce_consistent_results(self):
        rect = Rectangle(30, 15)
        first_pass = list(rect)
        second_pass = list(rect)
        self.assertEqual(first_pass, [{'length': 30}, {'width': 15}])
        self.assertEqual(second_pass, [{'length': 30}, {'width': 15}])

    def test_rectangle_view_endpoint(self):
        client = Client()
        response = client.get('/rectangle/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['length'], 10)
        self.assertEqual(data['width'], 5)
        self.assertEqual(data['iteration_output'], [
            {'length': 10},
            {'width': 5}
        ])
