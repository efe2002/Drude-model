
import pygame
import numpy as np
import random
import math
import sys

pygame.init()

WIDTH, HEIGHT = 1000, 800
a = 3.6
SCALE = 20

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 100, 100)
BLUE = (100, 100, 255)
YELLOW = (255, 255, 0)
GREEN = (100, 255, 100)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Drude Model")
clock = pygame.time.Clock()

# Particle count--->400
Nx, Ny = 14,14
ion_positions = np.array([
    [(i + 0.5) * a * SCALE, (j + 0.5) * a * SCALE]
    for i in range(Nx) for j in range(Ny)
])


# I want to start electrons a little bir right of the ions 
number_of_electrons = Nx * Ny
electrons_pos = np.array([
    [(i + 0.8) * a * SCALE, (j + 0.5) * a * SCALE]
    for i in range(Nx) for j in range(Ny)
])


#I want to imagine an E-field goes right. Then electrons goes left.
#İn collisions, electrons will randomly change their velocity direction
def random_dir():
    angle = random.uniform(0, 2 * math.pi)
    return np.array([math.cos(angle), math.sin(angle)])


# I am imagining an E field to the right
acc=np.array([-0.5,0]) #(-e/m_e) * E_field 
speed=np.array([3.0,3.0])
velocities = np.array([random_dir()*speed for _ in range(number_of_electrons)])

# Bu çarpışmayı test etmek için
ION_RADIUS = a * SCALE * 0.4
ELECTRON_RADIUS = 3
SAFE_DISTANCE = ION_RADIUS + ELECTRON_RADIUS + 2  # Extra margin

# Pre-compute ion grid
ION_CELL_SIZE = a * SCALE
ion_grid = {}
for idx, ion in enumerate(ion_positions):
    cell_x = int(ion[0] / ION_CELL_SIZE)
    cell_y = int(ion[1] / ION_CELL_SIZE)
    key = (cell_x, cell_y)
    if key not in ion_grid:
        ion_grid[key] = []
    ion_grid[key].append(ion)

font = pygame.font.SysFont('Arial', 16)


#Bu çarpışmayı hesaplamak ve elektronların ion içine girmesini engellemek için
def resolve_collision(electron_pos, velocity, ion_pos):
    """Properly resolve collision and ensure electron is placed safely outside ion"""
    # Calculate vector from ion to electron
    global speed
    #we calculated the distance between ion's and electrons
    to_electron = electron_pos - ion_pos
    distance = np.linalg.norm(to_electron)
    
    
    #eğer ki bu uzaklık 0'a indiyse bu demek ki electron ion'un içinde bunu engelliyoruz
    if distance < SAFE_DISTANCE:
        # Normalize and push electron to safe distance
        if distance > 0:
            direction = to_electron / distance
        else:
            # If exactly at center, use random direction
            direction = random_dir(1.0)*speed
            direction /= np.linalg.norm(direction)
        
        # Place electron at safe distance from ion
        safe_pos = ion_pos + direction * SAFE_DISTANCE
        
        # Generate new velocity away from collision
        new_velocity = random_dir()*speed
    
        return safe_pos, new_velocity
    
    
    return electron_pos, velocity


#elektron çarptı mı çarpmadımı onu kontrol ediyoruz
def check_collisions(electron_pos):
  
    cell_x = int(electron_pos[0] / ION_CELL_SIZE)
    cell_y = int(electron_pos[1] / ION_CELL_SIZE)
    
    #burda hücrelere ayırarak test ediyoruz
    for dx in [-1, 0, 1]:
        for dy in [-1, 0, 1]:
            check_cell = (cell_x + dx, cell_y + dy)
            if check_cell in ion_grid:
                for ion in ion_grid[check_cell]:
                    distance = np.linalg.norm(electron_pos - ion)
                    if distance < SAFE_DISTANCE:
                        return ion, distance
    return None, float('inf')

running = True
paused = False
frames = 0
fps = 0
last_time = pygame.time.get_ticks()
stuck_count = 0

while running:
    current_time = pygame.time.get_ticks()
    frames += 1
    if current_time - last_time >= 1000:
        fps = frames
        frames = 0
        last_time = current_time
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                paused = not paused
            elif event.key == pygame.K_r:
                # Reset simulation
                electrons_pos = np.array([
                    [(i + 0.8) * a * SCALE, (j + 0.5) * a * SCALE]
                    for i in range(Nx) for j in range(Ny)
                ])
                velocities = np.array([random_dir()*speed for _ in range(number_of_electrons)])
                stuck_count = 0
    
    if not paused:
        screen.fill(BLACK)
        
        #Bu ionları çizdiricek
        for ion in ion_positions:
            pygame.draw.circle(screen, RED, (int(ion[0]), int(ion[1])), int(ION_RADIUS))
            # Draw safe distance ring
            pygame.draw.circle(screen, (255, 100, 100, 50), (int(ion[0]), int(ion[1])), 
                             int(SAFE_DISTANCE), 1)
        
        # Update electrons with collision prevention
        dt = 0.3  # Smaller time step to prevent tunneling
        average_velocity=np.mean(velocities[:,0])
        
        
        for i in range(number_of_electrons):
            original_pos = electrons_pos[i].copy()
            
            # Proposed new position
            new_pos = electrons_pos[i] + velocities[i] * dt
            
            # Check for collisions along the path (continuous collision detection)
            collision_ion, min_distance = check_collisions(new_pos)
            
            if collision_ion is not None:
                # Resolve collision properly
                new_pos, new_velocity = resolve_collision(new_pos, velocities[i], collision_ion)
                velocities[i] = new_velocity
                stuck_count += 1
                
                # Visual feedback for collision
                pygame.draw.circle(screen, YELLOW, 
                                 (int(collision_ion[0]), int(collision_ion[1])), 
                                 int(ION_RADIUS + 5), 2)
            
            # Boundary collision
            if new_pos[0] < ELECTRON_RADIUS or new_pos[0] > WIDTH - ELECTRON_RADIUS:
                velocities[i, 0] *= -1
                new_pos[0] = max(ELECTRON_RADIUS, min(WIDTH - ELECTRON_RADIUS, new_pos[0]))
            if new_pos[1] < ELECTRON_RADIUS or new_pos[1] > HEIGHT - ELECTRON_RADIUS:
                velocities[i, 1] *= -1
                new_pos[1] = max(ELECTRON_RADIUS, min(HEIGHT - ELECTRON_RADIUS, new_pos[1]))
            
            
            #Bu da sağa doğru bir acc vericek
            electrons_pos[i] = new_pos
            
            if velocities[i][0]>-10:
               velocities[i]+=acc*dt #this line will make a accelaration to  the right

            #Also let's compute average speed of electrons
            average_velocity=np.mean(velocities[:,0])


            # Draw electron with trail
            pygame.draw.circle(screen, BLUE, (int(new_pos[0]), int(new_pos[1])), ELECTRON_RADIUS)
            pygame.draw.line(screen, GREEN, 
                           (int(original_pos[0]), int(original_pos[1])),
                           (int(new_pos[0]), int(new_pos[1])), 1)
    
    # Display info
    pygame.draw.rect(screen, (0, 0, 0, 180), (5, 5, 250, 120))
    info_text = [
        f"FPS: {fps}",
        f"Electrons: {number_of_electrons}",
        f"Collisions: {stuck_count}",
        "Space: Pause, R: Reset"
        f"Avg Electron Velocity: {average_velocity:.2f}",
    ]
    
    for i, text in enumerate(info_text):
        text_surface = font.render(text, True, WHITE)
        screen.blit(text_surface, (10, 10 + i * 20))
    
    if paused:
        pause_text = font.render("PAUSED", True, YELLOW)
        screen.blit(pause_text, (WIDTH - 100, 10))
    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()

