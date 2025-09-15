from django.test import TestCase
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.urls import reverse
from django.contrib.auth.models import User
from testapp.models import Calculation
import json

class ViewTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.list_url = reverse('calculation-list')

    def test_get_endpoint(self):
        Calculation.objects.create(num1=10.0, num2=5.0, operation='add', result=15.0)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['num1'], 10.0)

    def test_post_endpoint_addition(self):
        data = {'num1': 5.0, 'num2': 7.0, 'operation': 'add'}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['result'], 12.0)
        self.assertEqual(Calculation.objects.count(), 1)

    def test_post_endpoint_subtraction_positive(self):
        data = {'num1': 10.5, 'num2': 5.2, 'operation': 'sub'}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertAlmostEqual(response.data['result'], 5.3, places=7)
        calculation = Calculation.objects.get(pk=response.data['id'])
        self.assertAlmostEqual(calculation.result, 5.3, places=7)
        self.assertEqual(Calculation.objects.count(), 1)

    def test_post_endpoint_subtraction_negative_operands(self):
        data = {'num1': -10.5, 'num2': -5.2, 'operation': 'sub'}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertAlmostEqual(response.data['result'], -5.3, places=7)
        calculation = Calculation.objects.get(pk=response.data['id'])
        self.assertAlmostEqual(calculation.result, -5.3, places=7)
        self.assertEqual(Calculation.objects.count(), 1)

    def test_post_endpoint_subtraction_invalid_operand_type(self):
        data = {'num1': 'abc', 'num2': 5.2, 'operation': 'sub'}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('num1', response.data)
        self.assertEqual(Calculation.objects.count(), 0)

    def test_post_endpoint_multiplication_positive_floats(self):
        data = {'num1': 2.5, 'num2': 4.0, 'operation': 'mul'}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['result'], 10.0)
        calculation = Calculation.objects.get(pk=response.data['id'])
        self.assertEqual(calculation.result, 10.0)
        self.assertEqual(Calculation.objects.count(), 1)

    def test_post_endpoint_multiplication_positive_and_negative_floats(self):
        data = {'num1': 3.0, 'num2': -2.0, 'operation': 'mul'}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['result'], -6.0)
        calculation = Calculation.objects.get(pk=response.data['id'])
        self.assertEqual(calculation.result, -6.0)
        self.assertEqual(Calculation.objects.count(), 1)

    def test_post_endpoint_rejection_multiplication_invalid_float1(self):
        data = {'num1': 'abc', 'num2': 5.0, 'operation': 'mul'}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('num1', response.data)
        self.assertEqual(Calculation.objects.count(), 0)

    def test_post_endpoint_division_valid(self):
        data = {'num1': 10.0, 'num2': 4.0, 'operation': 'div'}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['result'], 2.5)
        calculation = Calculation.objects.get(pk=response.data['id'])
        self.assertEqual(calculation.result, 2.5)
        self.assertEqual(Calculation.objects.count(), 1)

    def test_post_endpoint_division_by_zero(self):
        data = {'num1': 10.0, 'num2': 0.0, 'operation': 'div'}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('non_field_errors', response.data)
        self.assertEqual(Calculation.objects.count(), 0)

    def test_put_endpoint_updates_calculation(self):
        calculation = Calculation.objects.create(num1=5.0, num2=2.0, operation='mul', result=10.0)
        detail_url = reverse('calculation-detail', kwargs={'pk': calculation.pk})

        update_data = {'num1': 10.0, 'num2': 5.0, 'operation': 'add'}

        response = self.client.put(detail_url, update_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(response.data['num1'], 10.0)
        self.assertEqual(response.data['num2'], 5.0)
        self.assertEqual(response.data['operation'], 'add')
        self.assertEqual(response.data['result'], 15.0)  # Check if result is correctly recalculated

        updated_calculation = Calculation.objects.get(pk=calculation.pk)

        self.assertEqual(updated_calculation.num1, 10.0)
        self.assertEqual(updated_calculation.num2, 5.0)
        self.assertEqual(updated_calculation.operation, 'add')
        self.assertEqual(updated_calculation.result, 15.0)

    def test_delete_endpoint_deletes_calculation(self):
        calculation = Calculation.objects.create(num1=5.0, num2=2.0, operation='mul', result=10.0)
        detail_url = reverse('calculation-detail', kwargs={'pk': calculation.pk})

        response = self.client.delete(detail_url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        with self.assertRaises(Calculation.DoesNotExist):
            Calculation.objects.get(pk=calculation.pk)