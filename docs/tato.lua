---@meta

-- Lua Language Server declarations for source/Scripting/Script.cpp.
-- Editor use only. Loading this file at runtime would replace the bindings.

---Optional global callback. Runs once when a fresh scene is ready.
function start() end

---Optional global callback. Runs before components and physics.
---@param dt number Fixed simulation step in seconds (1/60).
function update(dt) end

---Optional global callback. Submit text here after scene rendering.
function draw() end

---The engine installs this table after evaluating the scene script.
---Use it inside callbacks and functions they invoke.
---@class Tato
tato = {}

---Check a case-sensitive entity name before a lookup that might fail.
---@param name string
---@return boolean
function tato.exists(name) end

---Copy the prototype's appearance, rotation, scale and body settings.
---The new entity starts visible. An unknown prototype raises an error.
---@param prototype string Existing entity name.
---@param name string New unique name.
---@param x number
---@param y number
---@param z number
---@return boolean created
---@return string|nil reason Only returned on failure.
function tato.spawn(prototype, name, x, y, z) end

---Immediately remove the named entity and its body.
---@param name string
function tato.remove(name) end

---World position in meters, or a sprite center in drawable pixels.
---@param name string
---@return number x
---@return number y
---@return number z
function tato.position(name) end

---Move the entity and any attached body, preserving velocity.
---@param name string
---@param x number
---@param y number
---@param z number
function tato.set_position(name, x, y, z) end

---Read the orientation as Euler angles in degrees.
---@param name string
---@return number x
---@return number y
---@return number z
function tato.rotation(name) end

---Rotate the entity and its body using Euler angles in degrees.
---@param name string
---@param x number
---@param y number
---@param z number
function tato.set_rotation(name, x, y, z) end

---Set positive visual scale. Existing box colliders keep their size.
---@param name string
---@param x number
---@param y number
---@param z number
function tato.set_scale(name, x, y, z) end

---Set the tint on a visual. Color channels normally range from 0 to 1.
---@param name string
---@param r number
---@param g number
---@param b number
---@param a? number Defaults to 1.
function tato.set_color(name, r, g, b, a) end

---Toggle rendering. Components and physics keep running.
---@param name string
---@param visible boolean
function tato.set_visible(name, visible) end

---Linear velocity in meters per second. Zero for static or absent bodies.
---@param name string
---@return number vx
---@return number vy
---@return number vz
function tato.velocity(name) end

---Set the linear velocity of a dynamic body in meters per second.
---@param name string
---@param vx number
---@param vy number
---@param vz number
function tato.set_velocity(name, vx, vy, vz) end

---Cast a segment from (x, y, z) through displacement (dx, dy, dz).
---A hit returns five values. A miss returns only nil.
---@param x number
---@param y number
---@param z number
---@param dx number
---@param dy number
---@param dz number
---@param ignore? string Entity to exclude.
---@return string|nil name Closest hit entity.
---@return number|nil hitX
---@return number|nil hitY
---@return number|nil hitZ
---@return number|nil fraction Distance along the segment from 0 to 1.
function tato.raycast(x, y, z, dx, dy, dz, ignore) end

---Set the camera pose. Keep the viewing direction independent of camera up.
---@param eyeX number
---@param eyeY number
---@param eyeZ number
---@param targetX number
---@param targetY number
---@param targetZ number
---@param orthoHeight? number Omit to retain projection, 0 for perspective, positive for orthographic.
function tato.set_camera(eyeX, eyeY, eyeZ, targetX, targetY, targetZ, orthoHeight) end

---Check whether a key or button is held.
---@param key string SDL scancode name, Mouse1/2/3 or Pad:button.
---@return boolean
function tato.down(key) end

---True during the first simulation tick after a press. Read in update().
---@param key string SDL scancode name, Mouse1/2/3 or Pad:button.
---@return boolean
function tato.pressed(key) end

---Read a controller axis. Sticks range from -1 to 1, triggers from 0 to 1.
---@param name "leftx"|"lefty"|"rightx"|"righty"|"lefttrigger"|"righttrigger"
---@return number
function tato.axis(name) end

---Cursor position in drawable pixels from the top left.
---@return number x
---@return number y
function tato.mouse() end

---Drawable size in physical pixels.
---@return number width
---@return number height
function tato.size() end

---Omit all coordinates for ordinary playback or supply all three for spatial audio.
---@overload fun(file: string, volume?: number, loop?: boolean): integer
---@param file string Project-relative audio file.
---@param volume number|nil Linear gain from 0 to 1. Defaults to 1.
---@param loop boolean|nil Defaults to false.
---@param x number
---@param y number
---@param z number
---@return integer handle Positive on success or zero on failure.
function tato.play(file, volume, loop, x, y, z) end

---Stop a sound. Unknown handles are ignored.
---@param handle integer
function tato.stop(handle) end

---Update a spatial sound's world position.
---@param handle integer
---@param x number
---@param y number
---@param z number
function tato.move_sound(handle, x, y, z) end

---Set master gain.
---@param gain number Clamped to 0 through 1.
function tato.volume(gain) end

---Select a language from the manifest. Unknown codes leave it unchanged.
---@param code string
function tato.language(code) end

---Look up an English source string. Missing translations return the source.
---@param source string
---@return string
function tato.translate(source) end

---Submit white overlay text in draw() only. The origin is the top left.
---@param x number Drawable pixels.
---@param y number Drawable pixels.
---@param message string
function tato.text(x, y, message) end

---Request a scene change between frames. The last request wins.
---@param file string Project-relative path to a scene JSON file.
function tato.load_scene(file) end

---Request shutdown. Return from the callback to give control back to the engine.
function tato.quit() end
