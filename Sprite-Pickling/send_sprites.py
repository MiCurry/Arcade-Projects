import sys
import random
import timeit

import pickle
from multiprocessing import Pool, Process, Queue

import arcade

HEIGHT = 1000
WIDTH = 1000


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

def make_sprite(n_sprites: int, queue : Queue) -> bytes:
    #print(f"Making sprites: {n_sprites}")

    for i in range(0, n_sprites):
        sprite = MySprite(i, 
            start_x=random.uniform(0+10, HEIGHT-10),
            start_y=random.uniform(0+10, WIDTH-10),
            scale=random.uniform(0, 1))

        queue.put(sprite)


class SpritePicklerManager:
    def __init__(self, ntasks, sprites_to_do):
        self.ntasks = ntasks
        self.sprites_to_do = sprites_to_do
        self.determine_process_speification()
        self.running_tasks = []
        self.queue = Queue()
        self.sprite_list = arcade.SpriteList(capacity=self.sprites_to_do,
            lazy=True
        )
        #self.sprite_list = arcade.SpriteList()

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
        task = Process(target=make_sprite, args=(self.task_sprite_specification[task_n], self.queue))
        self.running_tasks.append(task)
        task.start()

    def join_with_any_done_tasks(self):
        exptected_items = 0
        while(exptected_items != self.sprites_to_do):
            item = self.queue.get()
            self.sprite_list.append(item)
            exptected_items += 1

        for task in self.running_tasks:
            task.join()

    def make_sprites(self):
       print("="*80)

       for task in range(0, self.ntasks):
           self.start_sprite_maker(task)

       self.joined_tasks = 0
       self.join_with_any_done_tasks()

       n_sprites_recived = 0

       print("Sprites recieved: ", len(self.sprite_list), "Requested: ", self.sprites_to_do)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog="sprite_pickler",
                                     description="Sprite pickler tester",
                                     epilog=None
                                    )


    pickler = SpritePicklerManager(ntasks=int(sys.argv[1]),
                                   sprites_to_do=int(sys.argv[2]))

    timer_sprite_creation = timeit.default_timer()
    sprites = pickler.make_sprites()
    timer_sprite_creation = timeit.default_timer() - timer_sprite_creation

    print("\nSprite creation time: ", timer_sprite_creation)

    #game = MyGame(sprites)
    #arcade.run()
