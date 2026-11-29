(define (problem p09)
  (:domain blocks-complex)
  (:objects
    c_light c_heavy - crane
    t1 - table
    hb lb - block
  )
  (:init
    (handempty c_light)
    (handempty c_heavy)
    (heavy-capable c_heavy)
    (heavy hb)
    (on lb hb)
    (ontable hb t1)
    (clear lb)
  )
  (:goal (and
    (on hb lb)
  ))
)