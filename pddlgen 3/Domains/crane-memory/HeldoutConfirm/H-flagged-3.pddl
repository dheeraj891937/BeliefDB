(define (problem cf3)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 t2 - table
    a b c - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (flagged t1)
    (ontable a t1)
    (ontable b t1)
    (clear a)
    (clear b)
    (ontable c t2)
    (clear c)
  )
  (:goal (and
    (on c b)
  ))
)
