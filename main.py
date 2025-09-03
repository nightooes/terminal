from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.core.window import Window
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.boxlayout import BoxLayout
from kivy.animation import Animation
from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse, Line
from kivy.clock import Clock
from kivy.config import Config
import socket
import threading
import os

# Полноэкранный режим
Window.fullscreen = 'auto'

class WaitingScreen(Screen):
    def __init__(self, **kwargs):
        super(WaitingScreen, self).__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')
        
        # Загрузка изображения для режима ожидания
        self.image = Image(source='waiting_bg.jpg', allow_stretch=True)
        layout.add_widget(self.image)
        
        self.add_widget(layout)

class PaymentScreen(Screen):
    def __init__(self, **kwargs):
        super(PaymentScreen, self).__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical', padding=50, spacing=50)
        
        # Метка с суммой оплаты
        self.amount_label = Label(text="0.00 ₽", font_size=80, size_hint=(1, 0.4))
        self.layout.add_widget(self.amount_label)
        
        # Метка с инструкцией
        self.instruction_label = Label(text="ПРИЛОЖИТЕ КАРТУ", font_size=40, size_hint=(1, 0.2))
        self.layout.add_widget(self.instruction_label)
        
        # Контейнер для анимации
        self.animation_container = Widget(size_hint=(1, 0.4))
        self.layout.add_widget(self.animation_container)
        
        self.add_widget(self.layout)
        self.animation_type = None
    
    def set_amount(self, amount):
        self.amount_label.text = f"{amount} ₽"
    
    def show_success(self):
        self.instruction_label.text = "УСПЕШНО!"
        self.show_animation("success")
    
    def show_failure(self):
        self.instruction_label.text = "НЕДОСТАТОЧНО СРЕДСТВ"
        self.show_animation("failure")
    
    def show_animation(self, anim_type):
        self.animation_type = anim_type
        self.animation_container.canvas.clear()
        
        with self.animation_container.canvas:
            # Анимация круга
            self.circle = Ellipse(pos=(self.animation_container.center_x - 50, 
                                      self.animation_container.center_y - 50), 
                                 size=(100, 100))
            
            # Анимация галочки или крестика
            if anim_type == "success":
                Color(0, 1, 0)  # Зеленый цвет
                self.checkmark = Line(points=[], width=2)
            else:
                Color(1, 0, 0)  # Красный цвет
                self.cross1 = Line(points=[], width=2)
                self.cross2 = Line(points=[], width=2)
        
        # Запуск анимации
        anim = Animation(size=(150, 150), duration=0.5)
        anim.start(self.circle)
        
        if anim_type == "success":
            Clock.schedule_once(self.draw_checkmark, 0.5)
        else:
            Clock.schedule_once(self.draw_cross, 0.5)
    
    def draw_checkmark(self, dt):
        center_x = self.animation_container.center_x
        center_y = self.animation_container.center_y
        
        # Рисуем галочку
        points = [
            center_x - 40, center_y - 10,
            center_x - 10, center_y + 20,
            center_x + 40, center_y - 30
        ]
        self.checkmark.points = points
    
    def draw_cross(self, dt):
        center_x = self.animation_container.center_x
        center_y = self.animation_container.center_y
        
        # Рисуем крестик
        points1 = [
            center_x - 30, center_y - 30,
            center_x + 30, center_y + 30
        ]
        points2 = [
            center_x - 30, center_y + 30,
            center_x + 30, center_y - 30
        ]
        self.cross1.points = points1
        self.cross2.points = points2

class TerminalApp(App):
    def build(self):
        # Менеджер экранов
        self.sm = ScreenManager(transition=FadeTransition())
        
        # Экран ожидания
        self.waiting_screen = WaitingScreen(name='waiting')
        self.sm.add_widget(self.waiting_screen)
        
        # Экран оплаты
        self.payment_screen = PaymentScreen(name='payment')
        self.sm.add_widget(self.payment_screen)
        
        # Запуск сервера для получения команд
        self.start_server()
        
        return self.sm
    
    def start_server(self):
        # Запуск TCP-сервера в отдельном потоке
        def run_server():
            HOST = '0.0.0.0'  # Слушаем все интерфейсы
            PORT = 12345      # Произвольный порт
            
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind((HOST, PORT))
                s.listen()
                
                while True:
                    conn, addr = s.accept()
                    with conn:
                        data = conn.recv(1024).decode('utf-8')
                        if data:
                            self.process_command(data)
        
        server_thread = threading.Thread(target=run_server)
        server_thread.daemon = True
        server_thread.start()
    
    def process_command(self, command):
        # Обработка команд от компьютера
        if command.startswith("PAY:"):
            amount = command[4:]
            self.show_payment_screen(amount)
        elif command == "SUCCESS":
            self.show_success()
        elif command == "FAIL":
            self.show_failure()
        elif command == "RESET":
            self.show_waiting_screen()
    
    def show_payment_screen(self, amount):
        self.payment_screen.set_amount(amount)
        self.sm.current = 'payment'
    
    def show_success(self):
        if self.sm.current == 'payment':
            self.payment_screen.show_success()
            Clock.schedule_once(self.reset_to_waiting, 3)  # Через 3 секунды вернуться в режим ожидания
    
    def show_failure(self):
        if self.sm.current == 'payment':
            self.payment_screen.show_failure()
            Clock.schedule_once(self.reset_to_waiting, 3)  # Через 3 секунды вернуться в режим ожидания
    
    def reset_to_waiting(self, dt):
        self.sm.current = 'waiting'
    
    def show_waiting_screen(self):
        self.sm.current = 'waiting'

if __name__ == '__main__':
    TerminalApp().run()