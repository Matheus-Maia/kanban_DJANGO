import json
from channels.generic.websocket import AsyncWebsocketConsumer


class TasksConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add("tasks", self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("tasks", self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        # For now we ignore client messages; keep consumer minimal
        pass

    async def task_changed(self, event):
        # event will contain keys like 'event' and 'task_id'
        await self.send(text_data=json.dumps(event))
