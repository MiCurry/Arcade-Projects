import sys
import signal
import random
import timeit
import argparse

import pickle
from multiprocessing import Process, Queue

import arcade

HEIGHT = 1000
WIDTH = 1000

def handle_child(signum, frame):
    print(f"Handled signal: {signum} {frame}")
    

#signal.signal(signal.SIGCHLD, handle_child)


class MyGame(arcade.Window):
    """ Main application class. """

    def __init__(self, sprite_list):
        """ Initializer """
        # Call the parent class initializer
        self.sprite_list = sprite_list

        super().__init__(HEIGHT, WIDTH, "Sprite List Tester")

        arcade.set_background_color(arcade.color.AMAZON)

    def on_draw(self):
        self.sprite_list.draw()
        sys.exit(0)

    def on_update(self, delta_time):
        """ Movement and game logic """
        self.sprite_list.update()


class MySprite(arcade.Sprite):
    def __init__(self, idx, start_x, start_y, scale):
        icon = ":resources:images/animated_characters/female_person/femalePerson_idle.png"
        self.idx = idx
        super().__init__(icon, scale)
        self.center_x = start_x
        self.center_y = start_y


def make_sprite(n_sprites: int,
                queue : Queue,
                lazy=True,
                capacity=None) -> bytes:
    print(f"Making sprites: {n_sprites} - lazy: {lazy} - capacity: {capacity}")
    if capacity is None:
        capacity=100

    spriteList = arcade.SpriteList(lazy=lazy, capacity=capacity)
    
    for i in range(0, n_sprites):
        spriteList.append(MySprite(i, 
            start_x=random.uniform(0+10, HEIGHT-10),
            start_y=random.uniform(0+10, WIDTH-10),
            scale=random.uniform(0, 1)))

    queue.put(spriteList)


class SpritePicklerManager:
    def __init__(self,
                ntasks,
                sprites_to_do,
                capacity=100,
                lazy=True):
        self.ntasks = ntasks
        self.sprites_to_do = sprites_to_do
        self.determine_process_speification()
        self.running_tasks = []
        self.recv_lists = []
        self.queues = []
        self.all_sprites = arcade.SpriteList()
        self.capacity = capacity
        self.lazy = lazy

    def determine_process_speification(self):
        sprites_per_task = self.sprites_to_do // self.ntasks
        remainder = self.sprites_to_do % self.ntasks

        self.task_sprite_specification = []

        for task in range(0, self.ntasks):
            self.task_sprite_specification.append(sprites_per_task)

            if task == self.ntasks - 1:
                print(f"Adding remainder to {task}")
                self.task_sprite_specification[task] += remainder

        print(f"Ntasks: {self.ntasks}")
        print(f"nSprite: {self.sprites_to_do}")
        print(f"Sprites Per Task:  {sprites_per_task}")
        print(f"Remainder: {remainder}")
        print(f"Task Sprite Specification: {self.task_sprite_specification}")

    def n_running_tasks(self):
        return len(self.running_tasks)

    def start_sprite_maker(self, task_n):
        queue = Queue()
        self.queues.append(queue)
        task = Process(target=make_sprite, args=(self.task_sprite_specification[task_n],
            queue,
            self.lazy,
            self.capacity))
        self.running_tasks.append(task)
        task.start()

    def join_with_any_done_tasks(self):
        while(self.joined_tasks != self.ntasks):
            for idx, task in enumerate(self.running_tasks):
                queue = self.queues[idx]

                if queue.empty():
                    continue

                print(f"Reading from task {idx}'s queues...")
                #self.recv_lists.append(self.queues[idx].get())
                self.all_sprites.extend(self.queues[idx].get())
                self.joined_tasks += 1

        for task in self.running_tasks:
            task.join()


    def make_sprites(self):
       print("="*80)

       for task in range(0, self.ntasks):
           self.start_sprite_maker(task)

       self.joined_tasks = 0
       self.join_with_any_done_tasks()

       n_sprites_recived = 0

       for sl in self.recv_lists:
           n_sprites_recived += len(sl)
       
       print("Sprites recieved: ", n_sprites_recived, "Requested: ", self.sprites_to_do)
       return self.all_sprites


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} n_tasks n_sprites_to_make")


    parser = argparse.ArgumentParser(prog="Sprite Pickler",
                                     description="Sprite Pickler Tester",
                                     epilog=None
                                    )

    parser.add_argument('nTasks',
                        help='Number of tasks to use',
                        type=int)
    parser.add_argument('nSprites',
                        help='Number of sprites to make',
                        type=int)
    parser.add_argument('-c', '--capacity',
                        help='Set the capacity of sprites lists to how much they need to make',
                        type=int,
                        default=100)
    parser.add_argument('-l', '--lazy',
                        help='Do lazy loading of SpriteLists',
                        action='store_true',
                        default=False)

    args = parser.parse_args()

    pickler = SpritePicklerManager(ntasks=args.nTasks,
                                   sprites_to_do=args.nSprites,
                                   capacity=args.capacity,
                                   lazy=args.lazy)

    timer_sprite_creation = timeit.default_timer()
    sprites = pickler.make_sprites()
    timer_sprite_creation = timeit.default_timer() - timer_sprite_creation

    print("\nSprite creation time: ", timer_sprite_creation)

    game = MyGame(sprites)
    arcade.run()
