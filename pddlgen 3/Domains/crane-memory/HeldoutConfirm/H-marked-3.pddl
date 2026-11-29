(define (problem cm3)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    a b c m - block
  )
  (:init
    (handempty c1)
    (marked m)
    (ontable a t1)
    (ontable m t1)
    (clear a)
    (clear m)
    (ontable b t2)
    (ontable c t2)
    (clear b)
    (clear c)
  )
  (:goal (and
    (on c m)
    (on a b)
  ))
)
