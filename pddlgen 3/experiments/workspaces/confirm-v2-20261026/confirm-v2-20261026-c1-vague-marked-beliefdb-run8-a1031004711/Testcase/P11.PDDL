(define (problem p11)
  (:domain blocks-complex)
  (:objects
    c_light c_heavy - crane
    t1 t2 - table
    a b c - block
  )
  (:init
    (handempty c_light)
    (handempty c_heavy)
    (heavy-capable c_heavy)
    (heavy c)
    (on a b)
    (on b c)
    (ontable c t1)
    (clear a)
    (table-full t1)
  )
  (:goal (and
    (on a c)
    (on c b)
    (ontable b t2)
  ))
)